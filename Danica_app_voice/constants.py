from otree.api import BaseConstants


class C(BaseConstants):
    NAME_IN_URL = 'danica_survey_voice'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1
    MAX_TURNS = 100        # page slot ceiling for interviews capped by elapsed time
    INTERVIEW_TIME_LIMIT_SECONDS = 15 * 60
