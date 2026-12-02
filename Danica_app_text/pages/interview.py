import json
import time
from datetime import datetime
from otree.api import Page
from ..helpers import stamp
from ..constants import C
from .consent import has_given_consent


INTERVIEW_UI = {
    "en": {
        "title": "Interview",
        "interviewer": "Interviewer",
        "you": "You",
        "answer_label": "Your answer:",
        "submit": "Submit Answer",
        "loading": "Loading...",
        "generating": "Generating next question...",
        "answer_required": "Please enter your answer before proceeding.",
    },
    "es": {
        "title": "Entrevista",
        "interviewer": "Entrevistador",
        "you": "Tú",
        "answer_label": "Tu respuesta:",
        "submit": "Enviar respuesta",
        "loading": "Cargando...",
        "generating": "Generando la siguiente pregunta...",
        "answer_required": "Escribe tu respuesta antes de continuar.",
    },
}

INFORMATION_TEXT = {
    "en": {
        "intro": "In the first part of the study, an AI will interview you about your moral values and beliefs. You will answer by typing your responses.",
        "instructions": "On each interview page, type your answer in the response box and click “Submit Answer” to continue.",
        "time_limit": "The interview lasts 15 minutes.",
        "next_step": "When you are ready, click the blue “Next” button to begin the interview.",
    },
    "es": {
        "intro": "En la primera parte del estudio, una IA te hará una entrevista sobre tus valores y creencias morales. Responderás por escrito.",
        "instructions": "En cada página de la entrevista, escribe tu respuesta en el cuadro y pulsa “Submit Answer” para continuar.",
        "time_limit": "La entrevista dura 15 minutos",
        "next_step": "Cuando quieras, pulsa “Next” para comenzar la entrevista.",
    },
}


def get_opening_question(language):
    from ..llm_prompts import get_opening_question as get_prompt_opening_question
    return get_prompt_opening_question(language)

def _show_feedback_page():
    from ..config_loader import get_config
    return bool(get_config()["interview"].get("show_feedback_page", False))

class Information(Page):
    form_model = 'player'
    form_fields = ['language']

    @staticmethod
    def vars_for_template(player):
        return dict(
            information_en=INFORMATION_TEXT["en"],
            information_es=INFORMATION_TEXT["es"],
        )

   # @staticmethod
   # def is_displayed(player): #activate when add consent page
        # return has_given_consent(player)

    @staticmethod
    def before_next_page(player, timeout_happened):
        stamp(player, 'information:submit')
        player.participant.vars['language'] = player.language


class InterviewMain(Page):
    form_model = 'player'
    form_fields = ['current_answer']

    @staticmethod
    def vars_for_template(player): #sends the html page the data that it needs
        language = player.participant.vars["language"]
        started_at = player.participant.vars.setdefault(
            "interview_started_at", time.time()
        )
        conversation = json.loads(player.conversation_json)

        if not conversation:
            conversation.append({
                "question": get_opening_question(language),
                "answer": "",
                "time_sent": datetime.utcnow().isoformat(),
                "time_received": None,
                "topic_id": 1,
                "is_follow_up": False,
            })
            player.conversation_json = json.dumps(conversation)

        return dict(
            conversation=conversation,
            language=language,
            ui=INTERVIEW_UI[language],
            ui_text_json=json.dumps(INTERVIEW_UI[language], ensure_ascii=False),
            remaining_seconds=max(
                0, C.INTERVIEW_TIME_LIMIT_SECONDS - (time.time() - started_at)
            ),
        )

    @staticmethod
    def before_next_page(player, timeout_happened):
        from ..llm_prompts import UserAnswer, generate_conversational_question

        conversation = json.loads(player.conversation_json)
        language = player.participant.vars["language"]
        _add_turn_metadata(conversation, language)
        started_at = player.participant.vars.setdefault(
            "interview_started_at", time.time()
        )

        response = (player.current_answer or "").strip()
        input_mode = "text" if response else "unknown"

        if response:
            conversation[-1]["answer"] = response
            conversation[-1]["input_mode"] = input_mode
            conversation[-1]["time_received"] = datetime.utcnow().isoformat()
        else:
            conversation[-1]["answer"] = "[No response detected]"
            conversation[-1]["input_mode"] = "unknown"
            conversation[-1]["time_received"] = datetime.utcnow().isoformat()

        if conversation[-1].get("interview_complete"):
            player.participant.vars["interview_complete"] = True
        elif time.time() - started_at >= C.INTERVIEW_TIME_LIMIT_SECONDS:
            _finish_interview_for_time_limit(player, conversation)
        else:
            qa_history = [
                UserAnswer(
                    question=entry["question"],
                    answer=entry["answer"],
                    topic_id=entry["topic_id"],
                    is_follow_up=entry["is_follow_up"],
                )
                for entry in conversation
                if entry.get("answer") and entry["answer"].strip()
            ]
            llm_turn = generate_conversational_question(qa_history, language=language)
            if time.time() - started_at >= C.INTERVIEW_TIME_LIMIT_SECONDS:
                _finish_interview_for_time_limit(player, conversation)
            else:
                conversation.append({
                    "question": llm_turn.interviewer_utterance,
                    "answer": "",
                    "time_sent": datetime.utcnow().isoformat(),
                    "topic_id": llm_turn.topic_id,
                    "is_follow_up": llm_turn.is_follow_up,
                    "interview_complete": llm_turn.interview_complete,
                })

        player.conversation_json = json.dumps(conversation)
        stamp(player, 'interviewmain:submit')

    @staticmethod
    def is_displayed(player):
        return (
            #has_given_consent(player) and not #activate when consent page is added
            not player.participant.vars.get("interview_complete", False)
        )


def _finish_interview_for_time_limit(player, conversation):
    conversation[-1]["interview_complete"] = True
    conversation[-1]["completion_reason"] = "time_limit"
    player.participant.vars["interview_complete"] = True


def _add_turn_metadata(conversation, language):
    """Infer metadata for older conversation entries and retain it going forward."""
    from ..llm_prompts import TOPICS_BY_LANGUAGE
    from ..config_loader import get_config

    topics = TOPICS_BY_LANGUAGE[language]
    current_topic_id = 1
    final_topic_seen = False
    interview_config = get_config()["interview"]
    closing_question = interview_config.get(
        f"closing_question_{language}", interview_config.get("closing_question", "")
    )
    for index, entry in enumerate(conversation):
        question = entry.get("question", "")
        matched_topic_id = next(
            (
                topic_id
                for topic_id, topic in topics.items()
                if topic["question"] in question
            ),
            None,
        )

        if entry.get("interview_complete"):
            current_topic_id = entry.get("topic_id", current_topic_id)
            final_topic_seen = final_topic_seen or current_topic_id == len(topics)
            continue

        if "topic_id" not in entry:
            if matched_topic_id is not None:
                current_topic_id = matched_topic_id
                entry["topic_id"] = matched_topic_id
                entry["is_follow_up"] = False
                if matched_topic_id == len(topics):
                    if final_topic_seen and not entry["is_follow_up"]:
                        entry["interview_complete"] = True
                    final_topic_seen = True
            elif index == 0:
                entry["topic_id"] = 1
                entry["is_follow_up"] = False
            else:
                entry["topic_id"] = current_topic_id
                entry["is_follow_up"] = True
        else:
            current_topic_id = entry["topic_id"]
            entry.setdefault("is_follow_up", False)
            if current_topic_id == len(topics):
                if (
                    final_topic_seen
                    and not entry["is_follow_up"]
                    and question.strip() == topics[len(topics)]["question"].strip()
                ):
                    entry["interview_complete"] = True
                final_topic_seen = True

        if (
            closing_question
            and not entry.get("is_follow_up", False)
            and closing_question.strip() != topics[len(topics)]["question"].strip()
            and question.strip().endswith(closing_question.strip())
        ):
            entry["interview_complete"] = True

    return conversation
