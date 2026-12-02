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
        "transcript_title": "Transcript preview",
        "transcript_help": "Please review the transcript, then submit your answer.",
        "start_recording": "🎤 Start Recording",
        "stop_recording": "🛑 Stop Recording",
        "record_again": "🔴 Record Again",
        "recording_saved": "✅ Recording saved",
        "listen_back": "🎧 Listen back",
        "stop_listening": "⏹ Stop",
        "submit": "Submit Answer",
        "loading": "Loading...",
        "transcribing": "Transcribing your answer, please wait...",
        "generating": "Generating next question...",
        "transcribe_failed": "We couldn't transcribe your recording. Please try recording again.",
        "microphone_denied": "Microphone access was denied. Please allow it in your browser to continue.",
        "recording_error": "Could not start recording. Check that your microphone is available and permitted, then try again.",
        "wait_transcription": "Please wait while your voice answer is transcribed.",
        "answer_required": "Please record your answer before proceeding.",
    },
    "es": {
        "title": "Entrevista",
        "interviewer": "Entrevistador",
        "you": "Tú",
        "transcript_title": "Vista previa de la transcripción",
        "transcript_help": "Revisa la transcripción antes de enviar tu respuesta.",
        "start_recording": "🎤 Iniciar grabación",
        "stop_recording": "🛑 Detener grabación",
        "record_again": "🔴 Grabar de nuevo",
        "recording_saved": "✅ Grabación guardada",
        "listen_back": "🎧 Escuchar grabación",
        "stop_listening": "⏹ Detener",
        "submit": "Enviar respuesta",
        "loading": "Cargando...",
        "transcribing": "Transcribiendo tu respuesta; espera, por favor...",
        "generating": "Generando la siguiente pregunta...",
        "transcribe_failed": "No se pudo transcribir la grabación. Inténtalo de nuevo, por favor.",
        "microphone_denied": "No se ha permitido el acceso al micrófono. Activa el permiso en tu navegador para continuar.",
        "recording_error": "No se pudo iniciar la grabación. Comprueba que el micrófono esté disponible y autorizado, e inténtalo de nuevo.",
        "wait_transcription": "Espera a que se transcriba tu respuesta de voz.",
        "answer_required": "Graba tu respuesta antes de continuar.",
    },
}

INFORMATION_TEXT = {
    "en": {
        "intro": "In this part of the study, an AI will interview you about your moral values and beliefs. Please allow your browser to use your microphone.",
        "time_limit": "The interview lasts 15 minutes.",
        "recording": "Press “Start Recording“ to record your answer. When you are done, press “Stop Recording“. A transcript will appear; review it before submitting. You can record again or submit your answer.",
    },
    "es": {
        "intro": "En esta parte del estudio, una IA te hará una entrevista sobre tus valores y creencias morales. Permite que el navegador acceda al micrófono.",
        "time_limit": "La entrevista dura 15 minutos.",
        "recording": "Pulsa “Start Recording“ para grabar tu respuesta. Cuando termines, pulsa “Stop Recording“. Aparecerá una transcripción; revísala antes de enviarla. Puedes volver a grabar o enviar tu respuesta.",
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
    form_fields = ['voice_answer']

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

        response = (player.voice_answer or "").strip()
        input_mode = "voice" if response else "unknown"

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
            llm_turn = generate_conversational_question(qa_history, language)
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
