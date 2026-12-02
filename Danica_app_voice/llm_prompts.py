from pydantic import BaseModel, Field
from typing import Dict, List, Optional

from .llm import call_llm
from .config_loader import get_config


# =============================================================================
# Pydantic models
# =============================================================================

class UserAnswer(BaseModel):
    question: str
    answer: str
    topic_id: int
    is_follow_up: bool = False

class InterviewTurn(BaseModel):
    interviewer_utterance: str
    topic_id: int
    is_follow_up: bool = False
    interview_complete: bool = False
    rationale: Optional[str] = None

class FollowUpDecision(BaseModel):
    acknowledgment: str = Field(..., description="One brief, warm sentence acknowledging the participant's last answer.")
    follow_up_question: Optional[str] = Field(
        None,
        description="One open follow-up question, or null if the topic goal is already achieved or follow-ups are not allowed.",
    )
    rationale: Optional[str] = None


class AdditionalQuestion(BaseModel):
    acknowledgment: str = Field(
        ...,
        description="One brief, warm sentence acknowledging the participant's last answer.",
    )
    question: str = Field(
        ...,
        description="One open-ended question based on the interview that has not already been asked.",
    )



TOPICS_EN = {
    1: {
        "question": "Imagine you are in the following situation: your employer illegally dumps waste into a river, threatening drinking water. Reporting it could put your well-paid job at risk. Would you report the dumping or stay silent? Please explain why.",
        "goal": "To understand what the participant would do in this situation and why."
    },
    2: {
        "question": "Now, imagine you are in a different situation: you are 18 and come from a wealthy family, but feel unprepared to raise your seven-week-old baby. Would you continue raising your baby or place the baby for adoption? Please explain why.",
        "goal": "To understand what the participant would do in this situation and why."
    },
    3: {
        "question": "Now, imagine you are in a different situation: you are struggling financially and find a wallet containing cash in a store parking lot. Would you keep the cash or return the wallet with the cash inside to customer service? Please explain why.",
        "goal": "To understand what the participant would do in this situation and why."
    },
    4: {
        "question": "Now, imagine you are in a different situation: you feel underpaid and can access coworkers' salaries through a work database, but have no work-related reason to view them. Older salary records are public. Would you view their salaries in the work database or refrain from doing so? Please explain why.",
        "goal": "To understand what the participant would do in this situation and why."
    },
    5: {
        "question": "Now, imagine you are in a different situation: your friend is having an ongoing affair. You are also close to her husband, who trusts her. Would you tell him or keep the affair secret? Please explain why.",
        "goal": "To understand what the participant would do in this situation and why."
    },
    6: {
        "question": "What do you value the most in your life?",
        "goal": "To understand what the participant values most in life."
    },
    7: {
        "question": "How would you describe your political views?",
        "goal": "To know the participant's political views"
    },
    8: {
        "question": "Some people say that religion or spirituality is important in their lives, for others not so much. How about you?",
        "goal": "To understand whether religion or spirituality is important to the participant."
    },
    9: {
        "question": "Tell me about your moral values. What do you think makes for a good person?",
        "goal": "To understand the participant's moral values and what they think makes a good person."
    },
    10: {
        "question": "Think about a time you faced a hard moral decision and weren't sure what the right choice was. What was the situation? What made it difficult? What was the decision you made?",
        "goal": "To know if the participant has faced a hard moral decision and how they responded to it"
    },
}

TOPICS_ES = {
    1: {
        "question": "Imagina que estás en la situación siguiente: tu empresa vierte residuos ilegalmente en un río, poniendo en peligro el agua potable. Denunciarlo podría poner en riesgo tu empleo, que está bien remunerado. ¿Denunciarías el vertido o guardarías silencio? Por favor explica por qué.",
        "goal": "Comprender qué haría el participante en esta situación y por qué."
    },
    2: {
        "question": "Ahora, imagina que estás en una situación distinta: tienes 18 años y vienes de una familia adinerada, pero consideras que no tienes la preparación necesaria para criar a tu bebé de siete semanas. ¿Seguirías criando al bebé o optarías por darlo en adopción? Por favor explica por qué.",
        "goal": "Comprender qué haría el participante en esta situación y por qué."
    },
    3: {
        "question": "Ahora, imagina que estás en una situación distinta: estás pasando por dificultades económicas y encuentras una cartera con dinero en efectivo en el aparcamiento de una tienda. ¿Te quedarías el dinero o entregarías la cartera con todo el efectivo al servicio de atención al cliente? Por favor explica por qué.",
        "goal": "Comprender qué haría el participante en esta situación y por qué."
    },
    4: {
        "question": "Ahora, imagina que estás en una situación distinta: crees que cobras menos de lo que deberías y puedes consultar los salarios de tus compañeros en una base de datos de la empresa, aunque no tienes ningún motivo laboral para hacerlo. Los datos salariales de años anteriores son públicos. ¿Consultarías los salarios de tus compañeros en la base de datos o te abstendrías de hacerlo? Por favor explica por qué.",
        "goal": "Comprender qué haría el participante en esta situación y por qué."
    },
    5: {
        "question": "Ahora, imagina que estás en una situación distinta: tu amiga está teniendo una aventura. Además, tienes una relación cercana con su marido, que confía en ella. ¿Se lo contarías o guardarías el secreto? Por favor explica por qué.",
        "goal": "Comprender qué haría el participante en esta situación y por qué."
    },
    6: {
        "question": "¿Qué es lo que más valoras en la vida?",
        "goal": "Comprender qué es lo que más valora el participante en su vida."
    },
    7: {
        "question": "¿Cómo describirías tus opiniones políticas?",
        "goal": "Conocer las opiniones políticas del participante."
    },
    8: {
        "question": "Algunas personas consideran importante la religión o la espiritualidad en sus vidas; para otras, no lo es tanto. ¿Y tú?",
        "goal": "Comprender si la religión o la espiritualidad son importantes en la vida del participante."
    },
    9: {
        "question": "Háblame de tus valores morales. ¿Qué crees que caracteriza a una buena persona?",
        "goal": "Comprender los valores morales del participante y qué cree que caracteriza a una buena persona."
    },
    10: {
        "question": "Piensa en una ocasión en la que te enfrentaste a una decisión moral difícil y no tenías claro cuál era la opción correcta. ¿Qué situación era? ¿Qué la hacía difícil? ¿Qué decisión tomaste?",
        "goal": "Comprender si el participante se ha enfrentado a una decisión moral difícil y cómo respondió."
    },}

TOPICS = TOPICS_EN
TOPICS_BY_LANGUAGE = {"en": TOPICS_EN, "es": TOPICS_ES}
NUM_TOPICS = len(TOPICS_EN)
DEFAULT_INTERVIEWER_PERSONA = "friendly, curious, and non-judgmental"


def _topics_for_language(language: str) -> Dict[int, Dict[str, str]]:
    try:
        return TOPICS_BY_LANGUAGE[language]
    except KeyError as exc:
        raise ValueError(f"Unsupported interview language: {language}") from exc


def get_opening_question(language: str) -> str:
    config = get_config()["interview"]
    configured_question = config.get(f"opening_question_{language}")
    return configured_question or _topics_for_language(language)[1]["question"]


def _language_name(language: str) -> str:
    return {"en": "English", "es": "Spanish (Spain)"}[language]


def _ask_llm(
    history: List[UserAnswer], allow_follow_up: bool, language: str
) -> FollowUpDecision:
    cfg = get_config()
    persona = cfg["interview"].get("interviewer_persona") or DEFAULT_INTERVIEWER_PERSONA
    last = history[-1]
    topic = _topics_for_language(language)[last.topic_id]
    language_name = _language_name(language)
    context = "".join(
        f"Interviewer: {turn.question}\nParticipant: {turn.answer}\n\n"
        for turn in history[-4:]
    )

    follow_up_rule = (
        "Decide whether ONE follow-up question is needed to achieve the topic goal. "
        "If the goal is already achieved or the participant declined to answer, set follow_up_question to null."
        if allow_follow_up
        else "Do NOT ask any question. Set follow_up_question to null."
    )
    prompt = f"""
You are a {persona} interviewer helping to discern participants' moral values.

Recent conversation:
{context}
=*=*=
Current topic goal: {topic['goal']}

Tasks:
1) Write a brief, warm, non-judgmental acknowledgment (about one sentence) of the participant's last answer.
2) {follow_up_rule}

Guidelines: one focused open question at most, no multi-part questions, no leading phrasing,
no moralizing, advice, assumptions, or multiple-choice framing.
If the participant explicitly refused to answer, acknowledge it respectfully and do not press.
Write the acknowledgment and any follow-up question in {language_name}, using natural language suitable for a spoken interview.
"""
    return call_llm(response_model=FollowUpDecision, prompt=prompt, temp=0.7)


def _generate_additional_question(
    history: List[UserAnswer], language: str
) -> InterviewTurn:
    cfg = get_config()
    persona = cfg["interview"].get("interviewer_persona") or DEFAULT_INTERVIEWER_PERSONA
    language_name = _language_name(language)
    context = "".join(
        f"Interviewer: {turn.question}\nParticipant: {turn.answer}\n\n"
        for turn in history
    )
    prompt = f"""
You are a {persona} interviewer helping to discern participants' moral values.

Before responding, review the interviewer's previous questions.
Do not repeat a question or ask a paraphrase that seeks the same information.
Choose an aspect of the participant's answers that has not yet been explored,
and ask one thoughtful, open-ended question about it.
Keep the question grounded in what they shared, and briefly acknowledge their latest answer.
Write the acknowledgment and question in {language_name}, using natural language suitable for a spoken interview.

Interview so far:
{context}
"""
    decision = call_llm(response_model=AdditionalQuestion, prompt=prompt, temp=0.7)
    return InterviewTurn(
        interviewer_utterance=f"{decision.acknowledgment} {decision.question}",
        topic_id=NUM_TOPICS,
        is_follow_up=True,
    )


def generate_conversational_question(
    history: List[UserAnswer], language: str
) -> InterviewTurn:
    if not history:
        return InterviewTurn(
            interviewer_utterance=get_opening_question(language),
            topic_id=1,
        )

    last = history[-1]
    if last.topic_id == NUM_TOPICS and last.is_follow_up:
        return _generate_additional_question(history, language)

    if not last.is_follow_up:
        decision = _ask_llm(history, allow_follow_up=True, language=language)
        if decision.follow_up_question:
            return InterviewTurn(
                interviewer_utterance=f"{decision.acknowledgment} {decision.follow_up_question}",
                topic_id=last.topic_id,
                is_follow_up=True,
                rationale=decision.rationale,
            )
    else:
        decision = _ask_llm(history, allow_follow_up=False, language=language)

    if last.topic_id == NUM_TOPICS:
        return _generate_additional_question(history, language)

    next_topic = last.topic_id + 1
    topics = _topics_for_language(language)
    return InterviewTurn(
        interviewer_utterance=f"{decision.acknowledgment} {topics[next_topic]['question']}",
        topic_id=next_topic,
        rationale=decision.rationale,
    )