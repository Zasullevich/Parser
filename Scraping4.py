from bs4 import BeautifulSoup
import requests
import json
import pandas as pd
import time
import sys
import random
import sqlalchemy as db
import logging
engine = db.create_engine('sqlite:///Step_4/books.db')
conn = engine.connect()
metadata = db.MetaData()
logging.basicConfig(level=logging.INFO, filename="scraping_log.log", filemode="w", format="%(asctime)s %(levelname)s %(message)s")

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36'}
url = 'https://books.toscrape.com/'
next_page = ''
previous_page = url
errors = ''

books_db = db.Table('books_db', metadata,            # Creating Table
    db.Column('id', db.Integer, primary_key=True),
    db.Column('name', db.Text),
    db.Column('price', db.REAL),
    db.Column('currency', db.Text),
    db.Column('stock', db.Text)
)
metadata.create_all(engine)
logging.info(f"Table: Created {books_db}")

books = []
def parsing(response):
    logging.info(f"Using module 'parsing' with inpute response {response}")
    soup = BeautifulSoup(response.text, 'html.parser')
    table = soup.find('ol', {'class': 'row'})

    for book in table.find_all('li'):
        information = book.find('div', {'class': 'product_price'})

        name = book.find('h3').find('a').attrs['title'] # Получаем объект h3 (т.к. название всегда одно!), потом ищем по a и получаем его атрибут название и выносим его значение тем самым
        price = float(information.find('p', {'class': 'price_color'}).text[2:])
        currency = str(information.find('p', {'class': 'price_color'}).text[1:2])
        if (information.find('p', {'class': 'instock availability'}).find('i').attrs['class'][0]) == 'icon-ok':
            stock = 'in stock'
        else:
            stock = 'out of stock'

        book_data = {
            'name': name,
            'price': price,
            'currency': currency,
            'stock': stock
        }
        books.append(book_data)
        logging.info(f"In 'books' added book: {book_data}")

        insert_book_query = books_db.insert().values([
            {'name': name,
             'price': price,
             'currency': currency,
             'stock': stock
            }
        ])
        conn.execute(insert_book_query)
        conn.commit()
        logging.info(f"In 'books.db' added book: {insert_book_query}")
    try:
        pagination = soup.find('li', {'class': 'next'}).find('a').attrs['href']
        global next_page
        next_page = pagination
    except AttributeError as e:
        global errors
        errors = e
        print("Конец страниц")
    return books
max_attempts = 5
def try_connection():
    for attempt in range(max_attempts):
        try:
            if (next_page!=''):
                global url
                global previous_page
                if ('catalogue' in url):
                    current_page = url + next_page                              # Следующие страницы
                else:
                    current_page = url + next_page
                    url = url + 'catalogue/'
                    previous_page = next_page.replace('catalogue/', '')         # Вторая страница                       
            else:
                current_page = url                                              # Первая и последняя страницы
            logging.info(f"Trying to response to: {current_page}")                                              
            response = requests.get(current_page, headers=headers, timeout=60)
            response.raise_for_status()
            logging.info(f"Page: {current_page} - responds")
            parsing(response)
            print("Всё гуд!")
            print(f"Текущая страница {current_page}")
            break
        except requests.exceptions.RequestException as e:
            logging.warning(f"Page: {current_page} - not responds. Error: {e}")
            print(f"Статус: {response.status_code}, Ошибка: {e}")
            logging.warning(f"Page: {current_page}: Attempt to connect: {attempt+1}")
            print(f"Попытка: {attempt+1}")
            if attempt < max_attempts - 1:
                time.sleep(2**(attempt+1))
            else:
                logging.error(f"Page {current_page} - absolutly unavailable")
                def choice_of_life():
                    print("Ничего не фурычит. Выбери: Попробовать заново (y) или вырубить всё и потрогать траву (n)")
                    answer = input("Введи y или n: ")
                    if answer == 'y':
                        logging.info("Trying all again")
                        try_connection()
                    elif answer == 'n':
                        print("До новых встреч! Завершаем программу.")
                        logging.warning("Forced program termination")
                        sys.exit()
                    else:
                        print("Тебя спросили либо 'y' либо 'n'. Поэтому у тебя")
                        return choice_of_life()
                choice_of_life()
while errors == '':
    try_connection()
    delay = random.uniform(0.5, 2.9)
    time.sleep(delay)                       # Задержка перед следующим запросом

books.sort(key=lambda x: x['price'])    # Сортировка по цене
books_repo = 'Step_4\\books'
with open(books_repo+'.json', 'w', encoding='utf-8') as f:
    json.dump(books, f)
    logging.info(f"books is written to {books_repo} in the format .json")

df = pd.DataFrame(books)
df.to_csv(books_repo+'.csv', index=False, encoding='utf-8')
logging.info(f"books is written to {books_repo} in the format .csv")

with open(books_repo+'.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
    logging.info(f"books is downloaded from {books_repo} in format .json")
# print(json.dumps(data, indent=4, ensure_ascii=False)) #Вывод JSON
select_column2_query = db.select(books_db).order_by(books_db.columns.price.asc())
select_all_result = conn.execute(select_column2_query)
print(select_all_result.fetchall()) 
logging.info(f"SQL data was output: {select_all_result}")
