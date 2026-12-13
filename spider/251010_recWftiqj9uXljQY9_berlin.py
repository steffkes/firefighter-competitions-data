from util import FccSpider


class CompetitionSpider(FccSpider):
    name = __name__
    event_day_ids = [48, 49]
    event_id = 23
