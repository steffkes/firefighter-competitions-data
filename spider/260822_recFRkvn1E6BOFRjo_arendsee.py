from util import FccSpider


class CompetitionSpider(FccSpider):
    name = __name__
    event_day_ids = [59]
    event_id = 28
    age_group_fallback = "M"  # one finisher without age class
