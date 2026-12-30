"""Locate one kind of writing lead, without inferring related intent."""


def equal_gap(rows, index, gap):
    if index < 2 or not 2 <= gap <= 10:
        return False
    earlier=rows[index-2][0]
    prev=rows[index-1][0]
    return (earlier.date()==rows[index][0].date() and
            (prev.hour-earlier.hour)*60+prev.minute-earlier.minute==gap)
