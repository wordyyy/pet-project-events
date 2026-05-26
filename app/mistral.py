'''Mistral: сокращение описания + автотеги'''
import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()
MISTRAL_API_KEY = os.getenv('MISTRAL_API_KEY')
API_URL = 'https://api.mistral.ai/v1/chat/completions'
TIMEOUT = 30

SYSTEM_PROMPT = """Ты — помощник для краткого описания событий и мест в городах России.
На вход получаешь название и описание. Верни СТРОГО валидный JSON формата:
{"summary": "2-3 коротких предложения на русском, без воды",
 "tags": ["#тег1", "#тег2"]}
Теги: 2-5 штук, на русском, в нижнем регистре, с # в начале, пробелы заменены на _.
Допустимые категории: тип (#концерт, #выставка, #спектакль, #музей, #парк),
аудитория (#для_детей, #семейное), цена (#бесплатно, #платно),
особенности (#на_свежем_воздухе, #онлайн).
Никакого markdown, никаких пояснений — только JSON."""


def ask_mistral(title, description):
    '''Возвращает {summary, tags}; при ошибке — fallback с первыми 200 симв оригинала.'''
    if not MISTRAL_API_KEY:
        print('[ВНИМАНИЕ] MISTRAL_API_KEY не задан — возвращаю fallback')
        return {'summary': (description or '')[:200], 'tags': []}

    user_prompt = f'Название: {title}\nОписание: {description}'
    headers = {
        'Authorization': f'Bearer {MISTRAL_API_KEY}',
        'Content-Type':  'application/json',
    }
    payload = {
        'model': 'mistral-small-latest',
        'messages': [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user',   'content': user_prompt},
        ],
        'temperature':     0.3,
        'max_tokens':      300,
        'response_format': {'type': 'json_object'},
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=TIMEOUT)
    except requests.RequestException as e:
        print(f'[ОШИБКА] Mistral запрос: {e}')
        return {'summary': (description or '')[:200], 'tags': []}

    if response.status_code != 200:
        print(f'[ОШИБКА] Mistral: {response.status_code} - {response.text[:200]}')
        return {'summary': (description or '')[:200], 'tags': []}

    raw = response.json()['choices'][0]['message']['content']
    
    data = json.loads(raw)
    return {
        'summary': data.get('summary', '') or (description or '')[:200],
        'tags':    data.get('tags', []) or [],
    }


if __name__ == '__main__':
    title = 'Симфонический концерт в Парке Горького'
    description = ('В летнем амфитеатре Парка Горького пройдёт открытый концерт '
                   'симфонического оркестра. В программе — Чайковский, Рахманинов '
                   'и Стравинский. Вход свободный, начало в 19:00.')
    result = ask_mistral(title, description)
    print('Summary:', result['summary'])
    print('Tags:   ', result['tags'])
