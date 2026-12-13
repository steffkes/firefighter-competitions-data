from util import FccSpider


class CompetitionSpider(FccSpider):
    name = __name__
    event_day_ids = [56, 57]
    event_id = 27
