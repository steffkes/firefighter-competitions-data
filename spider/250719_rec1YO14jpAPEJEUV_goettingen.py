from util import FccSpider


class CompetitionSpider(FccSpider):
    name = __name__
    event_day_ids = [45, 46, 47]
    event_id = 22
    age_group_fallback = "M"  # one finisher without age class
