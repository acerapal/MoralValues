import json
from otree.api import Page
from ..helpers import stamp
from .consent import has_given_consent


class Feedback(Page):
    form_model = 'player'
    form_fields = ['final_feedback']

    @staticmethod
    #def is_displayed(player): #activte after consent page is added
        #return has_given_consent(player)

    @staticmethod
    def vars_for_template(player):
        language = player.participant.vars["language"]
        return {
            "feedback_ui": {
                "en": {
                    "title": "Any comments?",
                    "prompt": "Do you have any comments about the study? We welcome any thoughts — for example, if something was unclear, did not work as expected, felt repetitive, or stood out as interesting. This field is optional.",
                },
                "es": {
                    "title": "¿Tienes algún comentario?",
                    "prompt": "¿Tienes algún comentario sobre el estudio? Nos interesa conocer tu opinión: por ejemplo, si algo no quedó claro, no funcionó como esperabas, te pareció repetitivo o te llamó la atención. Este campo es opcional.",
                },
            }[language]
        }

    @staticmethod
    def before_next_page(player, timeout_happened):
        stamp(player, 'finalfeedback:submit')
