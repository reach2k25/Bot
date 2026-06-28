import os
import sqlite3
import uuid
import json
import html
import urllib.parse
import urllib.request
from pathlib import Path
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash, g, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash


def load_env():
    env_path = Path(__file__).resolve().parent / '.env'
    if not env_path.exists():
        return
    with env_path.open('r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()

app = Flask(__name__, instance_relative_config=True)
app.config.from_mapping(
    SECRET_KEY=os.environ.get('SECRET_KEY', 'quick-queue-secret-key'),
    DATABASE=os.path.join(app.instance_path, 'coffee.db'),
    TELEGRAM_BOT_TOKEN=os.environ.get('TELEGRAM_BOT_TOKEN', ''),
    TELEGRAM_CHAT_ID=os.environ.get('TELEGRAM_CHAT_ID', ''),
    TELEGRAM_GROUP_CHAT_ID=os.environ.get('TELEGRAM_GROUP_CHAT_ID', '')
)

os.makedirs(app.instance_path, exist_ok=True)

CATEGORY_LABELS = ['Hot Coffee', 'Iced Coffee', 'Matcha', 'Tea', 'Smoothies', 'Desserts']

TRANSLATIONS = {
    'en': {
        'nav_home': 'Home', 'nav_about': 'About', 'nav_drinks': 'Drinks', 'nav_contact': 'Contact',
        'search_placeholder': 'Find your coffee', 'cart': 'Cart', 'account': 'Account', 'login': 'Login',
        'register': 'Register', 'logout': 'Logout', 'view_profile': 'View Profile', 'my_orders': 'My Orders',
        'favorites': 'Favorites', 'popular_title': 'Popular Drinks', 'popular_subtitle': 'Curated coffee favorites ready for fast pre-order and pickup.',
        'explore_all': 'Explore All Drinks', 'daily_deals_title': 'Daily Deals',
        'daily_deals_text': 'Save 20% on your next order with code BREW20. Fresh picks, premium beans, and faster pickup.',
        'redeem_offer': 'Redeem Offer', 'trending_title': 'Trending Drinks', 'trending_subtitle': 'Popular flavors that our coffee community loves.',
        'about_title': 'About Quick Queue', 'about_subtitle': 'A premium pre-order platform built for coffee lovers who want fast pickup without skipping quality.',
        'our_story': 'Our Story', 'our_mission': 'Our Mission', 'our_team': 'Our Team',
        'story_text': 'Inspired by specialty cafés and modern convenience, Quick Queue blends warm design with seamless ordering.',
        'mission_text': 'Deliver exceptional coffee, faster pickup, and a premium digital experience every morning.',
        'team_text': 'Our baristas and developers craft each drink and page with care — from bean to browser.',
        'testimonials_title': 'Customer Testimonials', 'testimonials_subtitle': 'What coffee lovers say about our experience and queue.',
        'contact_title': 'Contact & Location', 'contact_subtitle': 'Need help with an order? Reach out and we’ll make your next pick-up perfect.',
        'store_locations': 'Store Locations', 'opening_hours': 'Opening Hours', 'phone': 'Phone', 'email': 'Email',
        'follow_us': 'Follow Us', 'send_message': 'Send Us a Message', 'send': 'Send', 'name': 'Name', 'message': 'Message',
        'drink_menu_title': 'Drink Menu', 'drink_menu_subtitle': 'Explore categories, filter by rating, and find your next coffee order.',
        'browse_menu': 'Browse Menu', 'filter_discover': 'Filter & Discover', 'filter_desc': 'Use the drink filters to refine your search by category, price, or popularity.',
        'categories': 'Categories', 'quick_search': 'Quick Search', 'quick_search_desc': 'Type the drink name in the search field to jump directly to your favorite.',
        'best_value': 'Best Value', 'best_value_desc': 'Find today\'s hottest drinks and take advantage of seasonal specials.',
        'add_to_cart': 'Add to Cart', 'login_title': 'Login to Quick Queue', 'login_subtitle': 'Access your profile, orders, and fast queue pickup settings.',
        'email': 'Email', 'password': 'Password', 'login_button': 'Login', 'new_customer': 'New customer?', 'create_account': 'Create an account',
        'register_title': 'Create your account', 'register_subtitle': 'Join Quick Queue and start ordering with queue-safe pickup.',
        'register_button': 'Register', 'already_account': 'Already have an account?', 'checkout_title': 'Checkout', 'checkout_subtitle': 'Finalize your order, choose pickup time, and complete your payment.',
        'pickup_payment': 'Pickup & Payment', 'pickup_time': 'Pickup Time', 'payment_method': 'Payment Method', 'promo_code': 'Promo Code', 'confirm_order': 'Confirm Order',
        'order_summary': 'Order Summary', 'subtotal': 'Subtotal', 'tax': 'Tax', 'total': 'Total', 'profile_title': 'Welcome back, {name}',
        'profile_subtitle': 'Review your profile details and discover your latest orders.', 'view_orders': 'View Orders', 'account_info': 'Account Info',
        'quick_actions': 'Quick Actions', 'quick_actions_text': 'Manage your queue status, favorites, and order history for faster service.', 'quick_checkout': 'Quick Checkout',
        'recent_orders': 'Recent Orders', 'recent_orders_subtitle': 'Your latest pre-order summaries appear here.', 'no_orders_yet': 'No orders yet. Start your first pre-order now.',
        'orders_title': 'My Orders', 'orders_subtitle': 'All of your coffee pre-orders are organized here for quick review.', 'no_orders_found': 'No orders found yet. Place your first pre-order today.',
        'placed_on': 'Placed', 'pickup_at': 'Pickup at', 'order': 'Order', 'member_since': 'Member since:', 'name_label': 'Name:'
    },
    'km': {
        'nav_home': 'ទំព័រដើម', 'nav_about': 'អំពី', 'nav_drinks': 'ភេសជ្ជៈ', 'nav_contact': 'ទំនាក់ទំនង',
        'search_placeholder': 'ស្វែងរកកាហ្វេរបស់អ្នក', 'cart': 'កន្ត្រក', 'account': 'គណនី', 'login': 'ចូល',
        'register': 'ចុះឈ្មោះ', 'logout': 'ចាកចេញ', 'view_profile': 'មើលប្រវត្តិរូប', 'my_orders': 'ការបញ្ជាទិញរបស់ខ្ញុំ',
        'favorites': 'ចំណូលចិត្ត', 'popular_title': 'ភេសជ្ជៈពេញនិយម', 'popular_subtitle': 'ភេសជ្ជៈដែលបានជ្រើសរើសសម្រាប់ការបញ្ជាទិញ និងការទទួលភេសជ្ជៈរហ័ស។',
        'explore_all': 'ស្វែងរកភេសជ្ជៈទាំងអស់', 'daily_deals_title': 'ការផ្តល់ជូនប្រចាំថ្ងៃ',
        'daily_deals_text': 'ទទួលបាន 20% បញ្ចុះតម្លៃសម្រាប់ការបញ្ជាទិញបន្ទាប់របស់អ្នកជាមួយកូដ BREW20។',
        'redeem_offer': 'ប្រើការផ្តល់ជូន', 'trending_title': 'ភេសជ្ជៈពេញនិយម', 'trending_subtitle': 'រសជាតិដែលសហគមន៍កាហ្វេរបស់យើងចូលចិត្ត។',
        'about_title': 'អំពី Quick Queue', 'about_subtitle': 'ប្លង់បញ្ជាទិញជាច្រើនសម្រាប់អ្នកចូលចិត្តកាហ្វេដែលចង់ទទួលបានការទទួលភេសជ្ជៈយ៉ាងរហ័ស។',
        'our_story': 'ជីវិតរឿងរបស់យើង', 'our_mission': 'បេសកកម្មរបស់យើង', 'our_team': 'ក្រុមការងាររបស់យើង',
        'story_text': 'បង្កើតឡើងពីកាហ្វេជPECIAL និងភាពងាយស្រួលទំនើប Quick Queue បញ្ចូលការរចនាដ៏ស្រស់ស្អាតជាមួយការបញ្ជាទិញដ៏រលូន។',
        'mission_text': 'ផ្តល់កាហ្វេដ៏ល្អិតល្អន់ ការទទួលភេសជ្ជៈយ៉ាងរហ័ស និងបទពិសោធន៍ឌីជីថលដ៏ល្អនៅរាល់ព្រឹក។',
        'team_text': 'បេរស្តាស និងអ្នកអភិវឌ្ឍន៍របស់យើងបង្កើតភេសជ្ជៈ និងទំព័រនីមួយៗដោយការថែរក្សា។',
        'testimonials_title': 'មតិត្រឡប់ពីអតិថិជន', 'testimonials_subtitle': 'អតិថិជនមើលឃើញអ្វីអំពីបទពិសោធន៍ និងជួររង់ចាំរបស់យើង។',
        'contact_title': 'ទំនាក់ទំនង និងទីតាំង', 'contact_subtitle': 'ត្រូវការជំនួយអំពីការបញ្ជាទិញ? ទាក់ទងយើងខ្ញុំដើម្បីធ្វើឱ្យការទទួលភេសជ្ជៈបន្ទាប់របស់អ្នកល្អឥតខ្ចោះ។',
        'store_locations': 'ទីតាំងហាង', 'opening_hours': 'ម៉ោងបើក', 'phone': 'ទូរស័ព្ទ', 'email': 'អ៊ីមែល',
        'follow_us': 'តាមដានយើង', 'send_message': 'ផ្ញើសារ', 'send': 'ផ្ញើ', 'name': 'ឈ្មោះ', 'message': 'សារ',
        'drink_menu_title': 'ម៉ឺនុយភេសជ្ជៈ', 'drink_menu_subtitle': 'ស្វែងរកប្រភេទ ផ្ទៀងផ្ទាត់ដោយការវាយតម្លៃ និងរកភេសជ្ជៈបន្ទាប់របស់អ្នក។',
        'browse_menu': 'រុករកម៉ឺនុយ', 'filter_discover': 'ច្រោះ និងរកមើល', 'filter_desc': 'ប្រើតម្រងភេសជ្ជៈដើម្បីកំណត់ការស្វែងរកតាមប្រភេទ តម្លៃ ឬភាពពេញនិយម។',
        'categories': 'ប្រភេទ', 'quick_search': 'ស្វែងរករហ័ស', 'quick_search_desc': 'វាយបញ្ចូលឈ្មោះភេសជ្ជៈក្នុងវាលស្វែងរកដើម្បីទៅកាន់តម្លៃដែលអ្នកចូលចិត្ត។',
        'best_value': 'តម្លៃល្អបំផុត', 'best_value_desc': 'រកភេសជ្ជៈដែលកំពុងពេញនិយម និងទទួលបានការផ្តល់ជូនរដូវកាល។',
        'add_to_cart': 'បន្ថែមទៅកន្ត្រក', 'login_title': 'ចូលទៅ Quick Queue', 'login_subtitle': 'ចូលប្រើប្រវត្តិរូប ការបញ្ជាទិញ និងការកំណត់ការទទួលភេសជ្ជៈរហ័ស។',
        'email': 'អ៊ីមែល', 'password': 'ពាក្យសម្ងាត់', 'login_button': 'ចូល', 'new_customer': 'អតិថិជនថ្មី?', 'create_account': 'បង្កើតគណនី',
        'register_title': 'បង្កើតគណនីរបស់អ្នក', 'register_subtitle': 'ចូលរួម Quick Queue ដើម្បីចាប់ផ្តើមបញ្ជាទិញដោយមានការទទួលភេសជ្ជៈសុវត្ថិភាព។',
        'register_button': 'ចុះឈ្មោះ', 'already_account': 'មានគណនីរួចហើយ?', 'checkout_title': 'បញ្ជាក់បញ្ជាទិញ', 'checkout_subtitle': 'បញ្ចប់ការបញ្ជាទិញ ជ្រើសរើសពេលទទួល និងបំពេញការទូទាត់។',
        'pickup_payment': 'ពេលទទួល និងការទូទាត់', 'pickup_time': 'ពេលទទួល', 'payment_method': 'វិធីទូទាត់', 'promo_code': 'កូដបញ្ចុះតម្លៃ', 'confirm_order': 'បញ្ជាក់ការបញ្ជាទិញ',
        'order_summary': 'សង្ខេបការបញ្ជាទិញ', 'subtotal': 'សរុប', 'tax': 'ពន្ធ', 'total': 'សរុបចុងក្រោយ', 'profile_title': 'ស្វាគមន៍ត្រឡប់មកវិញ, {name}',
        'profile_subtitle': 'ពិនិត្យព័ត៌មានគណនី និងស្វែងរកការបញ្ជាទិញថ្មីៗរបស់អ្នក។', 'view_orders': 'មើលការបញ្ជាទិញ', 'account_info': 'ព័ត៌មានគណនី',
        'quick_actions': 'សកម្មភាពរហ័ស', 'quick_actions_text': 'គ្រប់គ្រងស្ថានភាពជួររង់ចាំ ចំណូលចិត្ត និងប្រវត្តិការបញ្ជាទិញសម្រាប់សេវាកម្មលឿនជាងមុន។', 'quick_checkout': 'បញ្ជាទិញរហ័ស',
        'recent_orders': 'ការបញ្ជាទិញថ្មីៗ', 'recent_orders_subtitle': 'សង្ខេបការបញ្ជាទិញថ្មីៗរបស់អ្នកបង្ហាញនៅទីនេះ។', 'no_orders_yet': 'មិនទាន់មានការបញ្ជាទិញ។ ចាប់ផ្តើមការបញ្ជាទិញដំបូងរបស់អ្នកឥឡូវនេះ។',
        'orders_title': 'ការបញ្ជាទិញរបស់ខ្ញុំ', 'orders_subtitle': 'ការបញ្ជាទិញកាហ្វេទាំងអស់របស់អ្នកត្រូវបានរៀបចំនៅទីនេះសម្រាប់ពិនិត្យមើលយ៉ាងងាយស្រួល។', 'no_orders_found': 'មិនទាន់មានការបញ្ជាទិញ។ ដាក់ការបញ្ជាទិញដំបូងរបស់អ្នកនៅថ្ងៃនេះ។',
        'placed_on': 'ដាក់នៅ', 'pickup_at': 'ទទួលនៅ', 'order': 'ការបញ្ជាទិញ', 'member_since': 'សមាជិកតាំងពី:', 'name_label': 'ឈ្មោះ:'
    }
}


def get_locale():
    return session.get('lang', 'en')


def get_translations():
    return TRANSLATIONS.get(get_locale(), TRANSLATIONS['en'])


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(app.config['DATABASE'])
        db.row_factory = sqlite3.Row
    return db


def query_db(query, args=(), one=False):
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def get_image_url(image_path):
    if not image_path:
        return url_for('static', filename='images/Logo.jpg')
    if image_path.startswith('http://') or image_path.startswith('https://') or image_path.startswith('/'):
        return image_path
    return url_for('static', filename=f'images/{image_path}')


def normalize_telegram_chat_id(chat_id):
    if not chat_id:
        return ''
    value = str(chat_id).strip()
    if not value:
        return ''
    if value.lower() in ('all', '@all'):
        return 'all'
    if value.startswith('http://') or value.startswith('https://'):
        parsed = urllib.parse.urlparse(value)
        path = parsed.path.strip('/')
        if path.startswith('t.me/'):
            path = path.split('t.me/', 1)[1]
        if path.lower() in ('all', '@all'):
            return 'all'
        if path.startswith('@') or path.startswith('+'):
            return path
        if path:
            return f'@{path}'
        return ''
    if value.isdigit() or (value.startswith('-') and value[1:].isdigit()):
        return value
    if value.startswith('@') or value.startswith('+'):
        if value.lower() == '@all':
            return 'all'
        return value
    return f'@{value}'


def resolve_telegram_chat_id(chat_id):
    normalized = normalize_telegram_chat_id(chat_id)
    if normalized == 'all':
        return 'all'
    if normalized.isdigit() or (normalized.startswith('-') and normalized[1:].isdigit()):
        return normalized

    bot_token = app.config.get('TELEGRAM_BOT_TOKEN', '')
    if not bot_token or not normalized:
        return ''

    try:
        url = f'https://api.telegram.org/bot{bot_token}/getUpdates'
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req, timeout=15) as response:
            data = json.loads(response.read().decode('utf-8'))
        if not data.get('ok'):
            return normalized

        target_username = normalized.lstrip('@')
        first_private = None
        for update in data.get('result', []):
            chat = None
            if isinstance(update, dict):
                if update.get('message'):
                    chat = update['message'].get('chat')
                elif update.get('callback_query'):
                    chat = update['callback_query'].get('message', {}).get('chat')
            if chat and chat.get('type') == 'private':
                if not first_private:
                    first_private = chat.get('id')
                if chat.get('username') == target_username:
                    return str(chat.get('id'))
        if first_private:
            return str(first_private)
    except Exception as exc:
        print('Telegram chat ID resolution failed:', exc)

    return normalized


def get_row_value(row, key, default=None):
    if row is None:
        return default
    if isinstance(row, dict):
        return row.get(key, default)
    return row[key] if key in row.keys() else default


def get_web_app_url():
    return app.config.get('WEB_APP_URL', 'http://127.0.0.1:5000').rstrip('/')


def send_telegram_message(chat_id, text, reply_markup=None, parse_mode='HTML'):
    bot_token = app.config.get('TELEGRAM_BOT_TOKEN', '')
    if not bot_token or not chat_id:
        return False
    payload = {'chat_id': str(chat_id), 'text': text, 'parse_mode': parse_mode, 'disable_web_page_preview': True}
    if reply_markup is not None:
        payload['reply_markup'] = reply_markup
    url = f'https://api.telegram.org/bot{bot_token}/sendMessage'
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            data = json.loads(response.read().decode('utf-8'))
            return data.get('ok', False)
    except Exception as exc:
        print(f'Telegram send failed for {chat_id}:', exc)
        return False


def build_drinks_menu_text(limit=10):
    drinks = query_db('SELECT name, category, price, description FROM drinks ORDER BY popularity DESC LIMIT ?', [limit])
    lines = ['<b>Our Menu</b>', 'Here are some of our most popular drinks:']
    if not drinks:
        lines.append('No drinks are available right now. Please visit the website later.')
    for drink in drinks:
        lines.append(f'• <b>{html.escape(drink["name"])}</b> ({html.escape(drink["category"])}) — ${float(drink["price"]):.2f}')
        lines.append(f'  {html.escape(drink["description"])}')
    lines.append('')
    lines.append('Use /checkout to complete your order or visit our website to place an order now.')
    return '\n'.join(lines)


def get_telegram_group_link():
    group_chat = app.config.get('TELEGRAM_GROUP_CHAT_ID', '').strip()
    if not group_chat:
        return ''
    if group_chat.startswith('http://') or group_chat.startswith('https://'):
        return group_chat
    normalized = normalize_telegram_chat_id(group_chat)
    if normalized.startswith('@'):
        return f'https://t.me/{normalized.lstrip("@")} '
    if normalized.startswith('+'):
        return f'https://t.me/{normalized}'
    return ''


def build_main_menu(chat_id):
    url = get_web_app_url()
    buttons = [
        [{'text': '☕ Browse Drinks', 'url': f'{url}/drinks'}],
        [{'text': '🛒 Checkout', 'url': f'{url}/checkout'}]
    ]
    group_link = get_telegram_group_link()
    if group_link:
        buttons.append([{'text': '👥 Join Group', 'url': group_link}])
    return {'inline_keyboard': buttons}


def build_order_notification_text(user, order_id, order_items, pickup_time, payment_method, total, promo_code):
    customer_name = html.escape(user['name']) if user else 'Guest'
    email_text = f'<b>Email:</b> {html.escape(user["email"])}\n' if user and user.get('email') else ''
    lines = [
        '<b>New Order Received</b>',
        f'<b>Order ID:</b> {order_id}',
        f'<b>Customer:</b> {customer_name}',
        email_text.strip(),
        f'<b>Pickup Time:</b> {html.escape(pickup_time)}',
        f'<b>Payment:</b> {html.escape(payment_method)}'
    ]
    if promo_code:
        lines.append(f'<b>Promo Code:</b> {html.escape(promo_code)}')
    lines.append('')
    lines.append('<b>Items:</b>')
    for item in order_items:
        item_name = html.escape(item.get('name', 'Unknown'))
        quantity = int(item.get('quantity', 1))
        size = html.escape(item.get('size', 'Regular'))
        price = float(item.get('price', 0))
        lines.append(f'• {item_name} x{quantity} ({size}) — ${price:.2f}')
    lines.append('')
    lines.append(f'<b>Total:</b> ${float(total):.2f}')
    app_url = get_web_app_url()
    lines.append(f'<a href="{app_url}/orders">View order details</a>')
    return '\n'.join([line for line in lines if line is not None])


def send_telegram_order_notification(user, order_id, order_items, pickup_time, payment_method, total, promo_code):
    text = build_order_notification_text(user, order_id, order_items, pickup_time, payment_method, total, promo_code)
    group_target = app.config.get('TELEGRAM_GROUP_CHAT_ID', '').strip()
    if group_target:
        normalized_group = normalize_telegram_chat_id(group_target)
        if normalized_group:
            send_telegram_message(normalized_group, text)
    admin_target = app.config.get('TELEGRAM_CHAT_ID', '').strip()
    normalized_admin = normalize_telegram_chat_id(admin_target)
    if normalized_admin and normalized_admin != normalize_telegram_chat_id(group_target):
        send_telegram_message(normalized_admin, text)


def handle_telegram_message(update):
    message = update.get('message') or update.get('edited_message') or {}
    text = message.get('text', '').strip()
    chat = message.get('chat', {})
    if not text or not chat:
        return
    chat_id = chat.get('id')
    username = chat.get('username')
    first_name = chat.get('first_name')
    last_name = chat.get('last_name')
    if chat.get('type') == 'private':
        add_telegram_subscriber(chat_id, username, first_name, last_name)
    lower = text.lower()
    if lower.startswith('/start'):
        welcome = ('Welcome to Quick Queue Coffee! ☕\n\n'
                   'I can show you our drink menu and help you open checkout.\n'
                   'Use /menu to see drinks, /checkout to place an order, or /help for commands.')
        send_telegram_message(chat_id, welcome, reply_markup=build_main_menu(chat_id))
        return
    if lower.startswith('/menu'):
        send_telegram_message(chat_id, build_drinks_menu_text(), reply_markup=build_main_menu(chat_id))
        return
    if lower.startswith('/checkout'):
        url = get_web_app_url() + '/checkout'
        send_telegram_message(chat_id, f'You can complete your order here:\n{url}', reply_markup=build_main_menu(chat_id))
        return
    if lower.startswith('/help'):
        help_text = ('Available commands:\n'
                     '/start - Show welcome menu\n'
                     '/menu - See available drinks\n'
                     '/checkout - Open checkout page\n'
                     '/help - Show this message')
        send_telegram_message(chat_id, help_text, reply_markup=build_main_menu(chat_id))
        return
    send_telegram_message(chat_id, 'Sorry, I did not understand that command. Type /help for available commands.', reply_markup=build_main_menu(chat_id))


def add_telegram_subscriber(chat_id, username=None, first_name=None, last_name=None):
    if not chat_id:
        return
    db = get_db()
    now = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    db.execute(
        'INSERT OR IGNORE INTO telegram_subscribers (chat_id, username, first_name, last_name, active, created_at, last_seen) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (str(chat_id), username, first_name, last_name, 1, now, now)
    )
    db.execute(
        'UPDATE telegram_subscribers SET username = ?, first_name = ?, last_name = ?, active = 1, last_seen = ? WHERE chat_id = ?',
        (username, first_name, last_name, now, str(chat_id))
    )
    db.commit()


@app.route('/telegram/webhook', methods=['GET', 'POST'])
def telegram_webhook():
    if request.method == 'GET':
        return jsonify({'status': 'Telegram webhook endpoint is active', 'method': 'GET'})

    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({'status': 'no payload'}), 400

    if data.get('message') or data.get('edited_message') or data.get('callback_query'):
        handle_telegram_message(data)
        return jsonify({'status': 'ok'})

    return jsonify({'status': 'ignored'})


def init_db():
    db = get_db()
    db.executescript('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        joined TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS drinks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        description TEXT NOT NULL,
        price REAL NOT NULL,
        rating REAL NOT NULL,
        image TEXT NOT NULL,
        ingredients TEXT NOT NULL,
        calories INTEGER NOT NULL,
        ice_level TEXT NOT NULL,
        sugar_level TEXT NOT NULL,
        popularity INTEGER NOT NULL,
        likes INTEGER NOT NULL
    );

    CREATE TABLE IF NOT EXISTS cart_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        cart_token TEXT,
        drink_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        size TEXT NOT NULL,
        ice_level TEXT NOT NULL,
        sugar_level TEXT NOT NULL,
        toppings TEXT,
        added_at TEXT NOT NULL,
        FOREIGN KEY(drink_id) REFERENCES drinks(id),
        FOREIGN KEY(user_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        cart_token TEXT,
        order_items TEXT NOT NULL,
        subtotal REAL NOT NULL,
        tax REAL NOT NULL,
        total REAL NOT NULL,
        promo_code TEXT,
        pickup_time TEXT NOT NULL,
        payment_method TEXT NOT NULL,
        created_at TEXT NOT NULL,
        status TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS telegram_subscribers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id TEXT UNIQUE NOT NULL,
        username TEXT,
        first_name TEXT,
        last_name TEXT,
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        last_seen TEXT NOT NULL
    );
    ''')
    drinks = query_db('SELECT id FROM drinks LIMIT 1')
    if not drinks:
        sample_drinks = [
            {
                'name': 'Velvet Caramel Latte',
                'category': 'Hot Coffee',
                'description': 'Silky espresso, steamed milk, and caramel swirl.',
                'price': 5.95,
                'rating': 4.8,
                'image': 'photo_2026-05-23_13-37-17.jpg',
                'ingredients': 'Espresso, milk, caramel syrup, whipped cream',
                'calories': 320,
                'ice_level': 'N/A',
                'sugar_level': 'Medium',
                'popularity': 98,
                'likes': 420
            },
            {
                'name': 'Mocha Frost',
                'category': 'Iced Coffee',
                'description': 'Cold brew with chocolate, ice, and cream.',
                'price': 6.45,
                'rating': 4.7,
                'image': 'photo_2026-05-23_13-37-44.jpg',
                'ingredients': 'Cold brew, chocolate, ice, milk',
                'calories': 290,
                'ice_level': 'High',
                'sugar_level': 'Medium',
                'popularity': 92,
                'likes': 390
            },
            {
                'name': 'Matcha Silk',
                'category': 'Matcha',
                'description': 'Velvety ceremonial matcha with creamy oat milk.',
                'price': 6.15,
                'rating': 4.9,
                'image': 'photo_2026-05-23_13-37-52.jpg',
                'ingredients': 'Matcha, oat milk, honey, vanilla',
                'calories': 260,
                'ice_level': 'Light',
                'sugar_level': 'Low',
                'popularity': 88,
                'likes': 310
            },
            {
                'name': 'Golden Chai Cream',
                'category': 'Tea',
                'description': 'Spiced chai with steamed milk and honey notes.',
                'price': 5.55,
                'rating': 4.6,
                'image': 'photo_2026-05-23_13-37-58.jpg',
                'ingredients': 'Chai, milk, honey, cinnamon',
                'calories': 280,
                'ice_level': 'N/A',
                'sugar_level': 'Medium',
                'popularity': 75,
                'likes': 280
            },
            {
                'name': 'Vanilla Bean Smoothie',
                'category': 'Smoothies',
                'description': 'Creamy smoothie with banana, vanilla and espresso.',
                'price': 6.85,
                'rating': 4.5,
                'image': 'photo_2026-05-23_13-38-02.jpg',
                'ingredients': 'Banana, vanilla, milk, espresso',
                'calories': 330,
                'ice_level': 'High',
                'sugar_level': 'Medium',
                'popularity': 82,
                'likes': 305
            },
            {
                'name': 'Hazelnut Affogato',
                'category': 'Desserts',
                'description': 'Espresso poured over hazelnut ice cream delight.',
                'price': 7.25,
                'rating': 4.9,
                'image': 'photo_2026-05-23_13-38-06.jpg',
                'ingredients': 'Espresso, hazelnut ice cream, cocoa',
                'calories': 410,
                'ice_level': 'N/A',
                'sugar_level': 'High',
                'popularity': 94,
                'likes': 450
            }
        ]
        for drink in sample_drinks:
            db.execute(
                'INSERT INTO drinks (name, category, description, price, rating, image, ingredients, calories, ice_level, sugar_level, popularity, likes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                (drink['name'], drink['category'], drink['description'], drink['price'], drink['rating'], drink['image'], drink['ingredients'], drink['calories'], drink['ice_level'], drink['sugar_level'], drink['popularity'], drink['likes'])
            )
    else:
        image_updates = {
            'Velvet Caramel Latte': 'photo_2026-05-23_13-37-17.jpg',
            'Mocha Frost': 'photo_2026-05-23_13-37-44.jpg',
            'Matcha Silk': 'photo_2026-05-23_13-37-52.jpg',
            'Golden Chai Cream': 'photo_2026-05-23_13-37-58.jpg',
            'Vanilla Bean Smoothie': 'photo_2026-05-23_13-38-02.jpg',
            'Hazelnut Affogato': 'photo_2026-05-23_13-38-06.jpg'
        }
        for name, filename in image_updates.items():
            db.execute('UPDATE drinks SET image = ? WHERE name = ? AND image LIKE ?', [filename, name, 'http%'])
    db.commit()


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def get_current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    return query_db('SELECT id, name, email, joined FROM users WHERE id = ?', [user_id], one=True)


def cart_items_for_session():
    token = session.get('cart_token')
    user_id = session.get('user_id')
    if user_id:
        return query_db('SELECT cart_items.*, drinks.name, drinks.price, drinks.image FROM cart_items JOIN drinks ON cart_items.drink_id = drinks.id WHERE user_id = ?', [user_id])
    return query_db('SELECT cart_items.*, drinks.name, drinks.price, drinks.image FROM cart_items JOIN drinks ON cart_items.drink_id = drinks.id WHERE cart_token = ?', [token])


def cart_count():
    items = cart_items_for_session()
    return sum(item['quantity'] for item in items)


@app.before_request
def setup_session():
    if 'cart_token' not in session:
        session['cart_token'] = str(uuid.uuid4())
    if 'lang' not in session:
        session['lang'] = 'en'
    session.permanent = True
    app.permanent_session_lifetime = timedelta(days=30)


@app.route('/set_language/<lang>')
def set_language(lang):
    if lang not in ('en', 'km'):
        lang = 'en'
    session['lang'] = lang
    return redirect(request.args.get('next', url_for('home')))


@app.route('/Fonts/<path:filename>')
def serve_font(filename):
    return send_from_directory(os.path.join(app.root_path, 'Fonts'), filename)


@app.route('/')
def home():
    user = get_current_user()
    popular = query_db('SELECT * FROM drinks ORDER BY popularity DESC LIMIT 6')
    trending = query_db('SELECT * FROM drinks ORDER BY likes DESC LIMIT 4')
    return render_template('index.html', user=user, popular=popular, trending=trending, cart_count=cart_count())


@app.route('/drinks')
def drinks_page():
    user = get_current_user()
    search = request.args.get('search', '').strip().lower()
    query = 'SELECT * FROM drinks'
    params = []
    if search:
        query += ' WHERE LOWER(name) LIKE ? OR LOWER(category) LIKE ? OR LOWER(description) LIKE ?'
        params = [f'%{search}%', f'%{search}%', f'%{search}%']
    query += ' ORDER BY popularity DESC'
    drinks = query_db(query, params)
    return render_template('drinks.html', user=user, drinks=drinks, categories=CATEGORY_LABELS, cart_count=cart_count())


@app.route('/about')
def about_page():
    user = get_current_user()
    return render_template('about.html', user=user, cart_count=cart_count())


@app.route('/contact', methods=['GET', 'POST'])
def contact_page():
    user = get_current_user()
    if request.method == 'POST':
        # Lightweight contact handler — show a flash and redirect
        flash((get_translations().get('send_message') or 'Message sent') + '!')
        return redirect(url_for('contact_page'))
    return render_template('contact.html', user=user, cart_count=cart_count())


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        user = query_db('SELECT * FROM users WHERE email = ?', [email], one=True)
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            flash('Welcome back, {}!'.format(user['name']), 'success')
            return redirect(url_for('home'))
        flash('Invalid credentials. Please try again.', 'error')
    return render_template('login.html', cart_count=cart_count())


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        if not name or not email or not password:
            flash('All fields are required.', 'error')
            return render_template('register.html', cart_count=cart_count())
        existing = query_db('SELECT id FROM users WHERE email = ?', [email], one=True)
        if existing:
            flash('Email already registered.', 'error')
            return render_template('register.html', cart_count=cart_count())
        db = get_db()
        db.execute('INSERT INTO users (name, email, password_hash, joined) VALUES (?, ?, ?, ?)',
                   (name, email, generate_password_hash(password), datetime.utcnow().strftime('%Y-%m-%d')))
        db.commit()
        user = query_db('SELECT * FROM users WHERE email = ?', [email], one=True)
        session['user_id'] = user['id']
        flash('Account created successfully. Welcome, {}!'.format(name), 'success')
        return redirect(url_for('home'))
    return render_template('register.html', cart_count=cart_count())


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('You have been logged out.', 'success')
    return redirect(url_for('home'))


@app.route('/profile')
def profile():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    orders = query_db('SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC', [user['id']])
    return render_template('profile.html', user=user, orders=orders, cart_count=cart_count())


@app.route('/orders')
def orders_page():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    orders = query_db('SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC', [user['id']])
    return render_template('orders.html', user=user, orders=orders, cart_count=cart_count())


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    user = get_current_user()
    items = cart_items_for_session()
    if not items:
        flash('Your cart is empty. Add a drink before checkout.', 'error')
        return redirect(url_for('home'))
    subtotal = sum(item['price'] * item['quantity'] for item in items)
    tax = round(subtotal * 0.08, 2)
    total = round(subtotal + tax, 2)
    if request.method == 'POST':
        pickup_time = request.form['pickup_time']
        payment_method = request.form['payment_method']
        promo_code = request.form['promo_code'].strip()
        discount = 0
        if promo_code.lower() == 'brew20':
            discount = 0.20
        promo_label = promo_code.upper() if promo_code else ''
        total_after_discount = total * (1 - discount)
        order_items = []
        for item in items:
            order_items.append({
                'name': item['name'],
                'quantity': item['quantity'],
                'size': item['size'],
                'price': item['price']
            })
        db = get_db()
        cursor = db.execute('INSERT INTO orders (user_id, cart_token, order_items, subtotal, tax, total, promo_code, pickup_time, payment_method, created_at, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                   (user['id'] if user else None, session.get('cart_token'), json.dumps(order_items), subtotal, tax, total_after_discount, promo_label, pickup_time, payment_method, datetime.utcnow().strftime('%Y-%m-%d %H:%M'), 'Confirmed'))
        order_id = cursor.lastrowid
        db.execute('DELETE FROM cart_items WHERE {} = ?'.format('user_id' if user else 'cart_token'), [user['id'] if user else session.get('cart_token')])
        db.commit()
        send_telegram_order_notification(user, order_id, order_items, pickup_time, payment_method, total_after_discount, promo_label)
        flash('Your order is confirmed! See it in your orders page.', 'success')
        return redirect(url_for('orders_page'))
    return render_template('checkout.html', user=user, items=items, subtotal=subtotal, tax=tax, total=total, cart_count=cart_count())


@app.route('/api/drinks')
def drinks_api():
    drinks = query_db('SELECT * FROM drinks')
    drink_list = []
    for drink in drinks:
        drink_data = dict(drink)
        drink_data['image'] = get_image_url(drink_data['image'])
        drink_list.append(drink_data)
    return jsonify(drink_list)


@app.route('/api/drink/<int:drink_id>')
def drink_detail(drink_id):
    drink = query_db('SELECT * FROM drinks WHERE id = ?', [drink_id], one=True)
    if not drink:
        return jsonify({'error': 'Drink not found'}), 404
    drink_data = dict(drink)
    drink_data['image'] = get_image_url(drink_data['image'])
    return jsonify(drink_data)


@app.route('/api/cart')
def cart_api():
    items = cart_items_for_session()
    cart_items = []
    for item in items:
        item_data = dict(item)
        item_data['image'] = get_image_url(item_data['image'])
        cart_items.append(item_data)
    subtotal = sum(item['price'] * item['quantity'] for item in cart_items)
    tax = round(subtotal * 0.08, 2)
    total = round(subtotal + tax, 2)
    return jsonify({
        'items': cart_items,
        'subtotal': subtotal,
        'tax': tax,
        'total': total,
        'count': sum(item['quantity'] for item in cart_items)
    })


@app.route('/api/cart/add', methods=['POST'])
def add_to_cart():
    data = request.get_json() or {}
    drink_id = data.get('drink_id')
    quantity = int(data.get('quantity', 1))
    size = data.get('size', 'Regular')
    ice_level = data.get('ice_level', 'Normal')
    sugar_level = data.get('sugar_level', 'Medium')
    toppings = data.get('toppings', '')
    if not drink_id:
        return jsonify({'error': 'Missing drink id'}), 400
    user_id = session.get('user_id')
    token = session.get('cart_token')
    existing = query_db('SELECT * FROM cart_items WHERE drink_id = ? AND {} = ? AND size = ? AND ice_level = ? AND sugar_level = ? AND toppings = ?'.format('user_id' if user_id else 'cart_token'),
                        [drink_id, user_id if user_id else token, size, ice_level, sugar_level, toppings], one=True)
    db = get_db()
    if existing:
        db.execute('UPDATE cart_items SET quantity = quantity + ? WHERE id = ?', [quantity, existing['id']])
    else:
        db.execute('INSERT INTO cart_items (user_id, cart_token, drink_id, quantity, size, ice_level, sugar_level, toppings, added_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                   (user_id, token, drink_id, quantity, size, ice_level, sugar_level, toppings, datetime.utcnow().isoformat()))
    db.commit()
    return jsonify({'success': True, 'cart_count': cart_count()})


@app.route('/api/cart/update', methods=['POST'])
def update_cart():
    data = request.get_json() or {}
    item_id = data.get('item_id')
    quantity = int(data.get('quantity', 1))
    if not item_id:
        return jsonify({'error': 'Missing item id'}), 400
    db = get_db()
    if quantity <= 0:
        db.execute('DELETE FROM cart_items WHERE id = ?', [item_id])
    else:
        db.execute('UPDATE cart_items SET quantity = ? WHERE id = ?', [quantity, item_id])
    db.commit()
    return jsonify({'success': True, 'cart_count': cart_count()})


@app.route('/api/cart/remove', methods=['POST'])
def remove_cart_item():
    data = request.get_json() or {}
    item_id = data.get('item_id')
    if not item_id:
        return jsonify({'error': 'Missing item id'}), 400
    db = get_db()
    db.execute('DELETE FROM cart_items WHERE id = ?', [item_id])
    db.commit()
    return jsonify({'success': True, 'cart_count': cart_count()})


@app.context_processor
def inject_global():
    return {'get_current_user': get_current_user, 'cart_count': cart_count, 'get_image_url': get_image_url, 'current_lang': get_locale(), 't': get_translations()}


if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(debug=True)
