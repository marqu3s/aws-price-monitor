import json
import sys
import time
import os
from datetime import datetime
from dotenv import load_dotenv

from scraper import AmazonPriceScraper, EmailNotifier, PriceMonitor

load_dotenv()


def load_products(config_file: str = 'config.json'):
    with open(config_file, 'r') as f:
        products = json.load(f)
    return [p for p in products if p.get('enabled', True)]


def monitor_all():
    products = load_products()
    
    separator = "=" * 60
    print(f"\n{separator}")
    print(f" INICIO - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{separator}\n")
    sys.stdout.flush()
    
    chromium_path = os.getenv('CHROMIUM_PATH', '/usr/bin/chromium-browser')
    chromedriver_path = os.getenv('CHROMEDRIVER_PATH', '/usr/bin/chromedriver')
    
    scraper = AmazonPriceScraper(
        headless=True,
        chromium_path=chromium_path if os.path.exists(chromium_path) else None,
        chromedriver_path=chromedriver_path if os.path.exists(chromedriver_path) else None
    )
    
    notifier = EmailNotifier(
        smtp_server=os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
        smtp_port=int(os.getenv('SMTP_PORT', '587')),
        username=os.getenv('SMTP_USERNAME'),
        password=os.getenv('SMTP_PASSWORD')
    )
    
    notify_email = os.getenv('NOTIFY_EMAIL')
    monitor = PriceMonitor(scraper, notifier)
    
    results = []
    
    for product in products:
        print(f"Checking: {product.get('name', product['url'])}")
        
        result = monitor.check_price(
            url=product['url'],
            target_price=product['target_price'],
            notify_email=notify_email
        )
        
        results.append(result)
        
        time.sleep(5)
    
    scraper.close()
    
    print("\n=== Summary ===")
    for r in results:
        status = "ABAIXO" if r['below_target'] else "acima"
        price = r['current_price'] or "N/A"
        title = r['product_title'][:40] if r['product_title'] else "Produto desconhecido"
        print(f"{title}: {price} - {status}")
    
    alerts = [r for r in results if r['below_target']]
    print(f"\n{len(alerts)} produto(s) abaixo do preco alvo!")
    print(f"\n{separator}")
    print(f" FIM - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{separator}\n")


if __name__ == '__main__':
    monitor_all()
