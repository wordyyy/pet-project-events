'''https://docs.kudago.com/api/'''
from datetime import datetime, time, timedelta
import requests

BASE = 'https://kudago.com/public-api/v1.4'
TIMEOUT = 10

def _day_range_timestamps(date_obj):
    start = datetime.combine(date_obj, time(0, 0, 0))
    end   = datetime.combine(date_obj, time(23, 59, 59))
    return int(start.timestamp()), int(end.timestamp())


def get_events(city_slug, date_obj):
    '''События в городе на конкретную дату. При ошибке — пустой список.'''
    actual_since, actual_until = _day_range_timestamps(date_obj)
    params = {
        'location':     city_slug,
        'actual_since': actual_since,
        'actual_until': actual_until,
        'fields':       'id,title,description,site_url,dates',
        'text_format':  'plain',
        'page_size':    10,
    }
    try:
        response = requests.get(f'{BASE}/events/', params=params, timeout=TIMEOUT)
    except requests.RequestException as e:
        print(f'[ОШИБКА] KudaGo events: {e}')
        return []

    if response.status_code != 200:
        print(f'[ОШИБКА] KudaGo events: {response.status_code} - {response.text[:200]}')
        return []

    return response.json().get('results', [])


def get_places(city_slug):
    '''Постоянные места в городе. При ошибке — пустой список.'''
    params = {
        'location':    city_slug,
        'fields':      'id,title,description,site_url',
        'text_format': 'plain',
        'page_size':   3,
    }
    try:
        response = requests.get(f'{BASE}/places/', params=params, timeout=TIMEOUT)
    except requests.RequestException as e:
        print(f'[ОШИБКА] KudaGo places: {e}')
        return []

    if response.status_code != 200:
        print(f'[ОШИБКА] KudaGo places: {response.status_code} - {response.text[:200]}')
        return []

    return response.json().get('results', [])


if __name__ == '__main__':
    from datetime import date, timedelta

    test_date = date.today() + timedelta(days=1)
    print(f'События в Москве на {test_date}')
    events = get_events('msk', test_date)
    print(f'Найдено: {len(events)} событий')
