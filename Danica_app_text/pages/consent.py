import json
from otree.api import Page
from ..helpers import stamp


def has_given_consent(player):
    language = player.participant.vars.get('language')
    if language == 'en':
        return player.field_maybe_none('consent_given_en') is True
    if language == 'es':
        return player.field_maybe_none('consent_given_es') is True
    return False


class Consent_EN(Page):
    form_model = 'player'
    form_fields = ['consent_given_en']

    @staticmethod
    def vars_for_template(player):
        from ..config_loader import get_config
        cfg = get_config()["study"]
        stamp(player, 'consent:render')
        return dict(
            consent_intro_en=cfg["consent_intro_en"],
            consent_highlight_en=cfg["consent_highlight_en"],
            consent_details_en=cfg.get("consent_details_en", ""),
        )

    def is_displayed(player):
        return player.participant.vars.get('language') == 'en'

    @staticmethod
    def before_next_page(player, timeout_happened):
        participant = player.participant
        pid = (
            participant.label
            or participant.vars.get('PROLIFIC_PID')
            or participant.vars.get('participantId')
            or ''
        )
        player.prolific_pid = pid
        player.prolific_study_id = (
            participant.vars.get('STUDY_ID')
            or participant.vars.get('study_id')
            or participant.vars.get('projectId')
            or ''
        )
        player.prolific_session_id = (
            participant.vars.get('SESSION_ID')
            or participant.vars.get('session_id')
            or participant.vars.get('assignmentId')
            or ''
        )
        stamp(player, 'consent:submit')

    def error_message(self, values):
        if values.get('consent_given_en') is None:
            return "Please indicate whether you consent to participate."
class Consent_ES(Page):
    form_model = 'player'
    form_fields = ['consent_given_es']

    @staticmethod
    def vars_for_template(player):
        from ..config_loader import get_config
        cfg = get_config()["study"]
        stamp(player, 'consent:render')
        return dict(
            consent_intro_es=cfg["consent_intro_es"],
            consent_highlight_es=cfg["consent_highlight_es"],
            consent_details_es=cfg.get("consent_details_es", ""),
        )

    @staticmethod
    def before_next_page(player, timeout_happened):
        participant = player.participant
        pid = (
            participant.label
            or participant.vars.get('PROLIFIC_PID')
            or participant.vars.get('participantId')
            or ''
        )
        player.prolific_pid = pid
        player.prolific_study_id = (
            participant.vars.get('STUDY_ID')
            or participant.vars.get('study_id')
            or participant.vars.get('projectId')
            or ''
        )
        player.prolific_session_id = (
            participant.vars.get('SESSION_ID')
            or participant.vars.get('session_id')
            or participant.vars.get('assignmentId')
            or ''
        )
        stamp(player, 'consent:submit')

    def error_message(self, values):
        if values.get('consent_given_es') is None:
            return "Por favor indique si consiente participar."

    def is_displayed(player):
        return player.participant.vars.get('language') == 'es'

def _testing_mode():
    """The condition picker is a testing tool - hidden once the study is
    deployed (OTREE_PRODUCTION set). In production every participant follows
    the route chosen by study.mode, assigned in creating_session."""
    import os
    return os.environ.get('OTREE_PRODUCTION') in (None, '', '0')


