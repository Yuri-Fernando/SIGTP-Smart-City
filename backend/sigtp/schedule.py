"""GTFS service dates and calendar exception precedence."""
from datetime import date

WEEKDAY = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def active_service_query(feed_id: str, service_date: str):
    try:
        day = date.fromisoformat(service_date)
        if day.isoformat() != service_date:
            raise ValueError
    except ValueError as exc:
        raise ValueError("Use a valid service date in YYYY-MM-DD format") from exc
    compact = day.isoformat().replace("-", "")
    weekday = WEEKDAY[day.weekday()]
    sql = f"""
        SELECT service_id FROM calendar
        WHERE feed_id=? AND start_date<=? AND end_date>=? AND {weekday}=1
        UNION
        SELECT service_id FROM calendar_dates WHERE feed_id=? AND date=? AND exception_type=1
        EXCEPT
        SELECT service_id FROM calendar_dates WHERE feed_id=? AND date=? AND exception_type=2
    """
    return sql, (feed_id, compact, compact, feed_id, compact, feed_id, compact)


def service_ids_for_day(con, feed_id: str, service_date: str) -> set[str]:
    sql, params = active_service_query(feed_id, service_date)
    return {row["service_id"] for row in con.execute(sql, params)}
