from util import FccSpider


class CompetitionSpider(FccSpider):
    name = __name__
    event_day_ids = [60]
    event_id = 29
