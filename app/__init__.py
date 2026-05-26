import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date as date_type

from dotenv import load_dotenv
from flask import Flask, render_template, request, flash, redirect, url_for

from .auth import auth_bp, init_oauth, login_required, current_user
from .db import init_db, Session
from .kudago import get_events, get_places
from .mistral import ask_mistral
from .models import SearchHistory

cities = {
    'msk':     'Москва',
    'spb':     'Санкт-Петербург',
    'nsk':     'Новосибирск',
    'ekb':     'Екатеринбург',
    'nnv':     'Нижний Новгород',
    'kzn':     'Казань',
    'vbg':     'Выборг',
    'smr':     'Самара',
    'krd':     'Краснодар',
    'sochi':   'Сочи',
    'ufa':     'Уфа',
    'krsk':    'Красноярск',
    'kev':     'Киров',
    'new':     'Набережные Челны',
    'vrn':     'Воронеж',
    'saratov': 'Саратов',
    'tmn':     'Тюмень',
}

load_dotenv()
init_db()

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY')
init_oauth(app)
app.register_blueprint(auth_bp)


@app.context_processor
def inject_user():
    return {'user': current_user()}


@app.route('/')
@login_required
def index():
    user = current_user()
    with Session() as s:
        recent = (s.query(SearchHistory)
                   .filter_by(user_id=user.id)
                   .order_by(SearchHistory.timestamp.desc())
                   .limit(5)
                   .all())
        recent_data = [
            {
                'city':          h.city,
                'city_name':     cities.get(h.city, h.city),
                'search_date':   h.search_date,
                'timestamp':     h.timestamp,
                'results_count': h.results_count,
            }
            for h in recent
        ]
    return render_template('index.html', cities=cities, recent=recent_data)


def _one_item(item):
    title = item.get('title', 'Без названия')
    title = title[:1].upper() + title[1:]
    description = item.get('description', '') or ''
    print(f'[Mistral] {title[:60]}')
    m = ask_mistral(title, description)
    return {
        'title':    title,
        'summary':  m['summary'],
        'tags_csv': ','.join(m['tags']),
        'url':      item.get('site_url', ''),
    }


def _process_kudago_items(items):
    '''Параллельно прогоняем items через Mistral, возвращает список dict-ов для шаблона.'''
    with ThreadPoolExecutor(max_workers=5) as pool:
        return list(pool.map(_one_item, items))


@app.route('/search')
@login_required
def search():
    user = current_user()
    city = request.args.get('city', '').strip()
    date_str = request.args.get('date', '').strip()

    if city not in cities:
        flash('Выберите город из списка.', 'error')
        return redirect(url_for('index'))

    try:
        event_date = date_type.fromisoformat(date_str)
    except ValueError:
        flash('Некорректная дата.', 'error')
        return redirect(url_for('index'))

    events = _process_kudago_items(get_events(city, event_date))
    places = _process_kudago_items(get_places(city))

    with Session() as s:
        s.add(SearchHistory(
            user_id=user.id,
            city=city,
            search_date=event_date,
            results_count=len(events) + len(places),
        ))
        s.commit()

    return render_template(
        'search.html',
        city_slug=city,
        city_name=cities.get(city, city),
        event_date=event_date,
        events=events,
        places=places,
    )


@app.route('/history')
@login_required
def history():
    user = current_user()
    with Session() as s:
        rows = (s.query(SearchHistory)
                 .filter_by(user_id=user.id)
                 .order_by(SearchHistory.timestamp.desc())
                 .all())
        history_data = [
            {
                'city':          h.city,
                'city_name':     cities.get(h.city, h.city),
                'search_date':   h.search_date,
                'timestamp':     h.timestamp,
                'results_count': h.results_count,
            }
            for h in rows
        ]
    return render_template('history.html', history=history_data)
