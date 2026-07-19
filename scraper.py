import re
import os
import sys
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from bs4 import BeautifulSoup

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)


class AmazonPriceScraper:
    def __init__(self, headless: bool = True, chromium_path: str = None, chromedriver_path: str = None):
        options = ChromeOptions()
        if headless:
            options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        if chromium_path:
            options.binary_location = chromium_path
        
        if chromedriver_path:
            service = Service(executable_path=chromedriver_path)
            self.driver = webdriver.Chrome(options=options, service=service)
        else:
            self.driver = webdriver.Chrome(options=options)
        
        self.wait = WebDriverWait(self.driver, 10)

    def _is_captcha_page(self, soup: BeautifulSoup) -> bool:
        return soup.find('form', attrs={'name': 'validateCaptcha'}) is not None

    @staticmethod
    def _parse_brl_amount(text: str) -> Optional[float]:
        """Parse a Brazilian-formatted amount (e.g. 'R$ 1.234,56') into a float."""
        match = re.search(r'[\d.,]+', text)
        if not match:
            return None
        number = match.group()
        if ',' in number:
            # '.' is the thousands separator, ',' is the decimal separator
            number = number.replace('.', '').replace(',', '.')
        try:
            return float(number)
        except ValueError:
            return None

    @staticmethod
    def _find_price_container(soup: BeautifulSoup):
        """Find the current price block, skipping strikethrough/list-price ones."""
        for elem in soup.find_all('span', class_='a-price'):
            classes = elem.get('class', [])
            if 'a-text-price' in classes:
                continue
            if elem.get('data-a-strike') == 'true':
                continue
            return elem
        return None

    def _extract_price(self, soup: BeautifulSoup) -> Optional[float]:
        price_container = self._find_price_container(soup)
        if price_container:
            offscreen = price_container.find('span', class_='a-offscreen')
            if offscreen and offscreen.get_text(strip=True):
                price = self._parse_brl_amount(offscreen.get_text())
                if price is not None:
                    return price

            whole_elem = price_container.find('span', class_='a-price-whole')
            if whole_elem:
                whole_text = re.sub(r'\D', '', whole_elem.get_text())
                if whole_text:
                    price = float(whole_text)
                    fraction_elem = price_container.find('span', class_='a-price-fraction')
                    if fraction_elem:
                        fraction_text = re.sub(r'\D', '', fraction_elem.get_text())
                        if fraction_text:
                            price += float(fraction_text) / 100
                    return price

        for elem in (
            soup.find('span', id='priceblock_ourprice'),
            soup.find('span', id='priceblock_dealprice'),
        ):
            if elem:
                price = self._parse_brl_amount(elem.get_text())
                if price is not None:
                    return price

        return None

    def get_price(self, url: str) -> Optional[float]:
        try:
            self.driver.get(url)
            self.wait.until(lambda d: d.execute_script('return document.readyState') == 'complete')

            soup = BeautifulSoup(self.driver.page_source, 'html.parser')

            if self._is_captcha_page(soup):
                logger.error("CAPTCHA blocked")
                return None

            price = self._extract_price(soup)
            if price is not None:
                logger.info(f"Price found: {price:.2f}")
                return price

            logger.warning(f"Price not found for URL: {url}")
            return None

        except Exception as e:
            logger.error(f"Error getting price: {e}")
            return None

    def get_product_title(self, url: str) -> Optional[str]:
        try:
            self.driver.get(url)
            self.wait.until(lambda d: d.execute_script('return document.readyState') == 'complete')
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            if self._is_captcha_page(soup):
                return None
            
            title = (
                soup.find('span', id='productTitle') or
                soup.find('h1', id='title') or
                soup.find('span', class_='product-title-word-break') or
                soup.find('h1', class_='product-title-word-break') or
                soup.find('div', id='title') or
                soup.find('h1', class_='a-size-large product-title-word-break')
            )
            
            if title:
                return title.get_text().strip()
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting product title: {e}")
            return None

    def close(self):
        self.driver.quit()


class EmailNotifier:
    def __init__(self, smtp_server: str, smtp_port: int, 
                 username: str, password: str, use_tls: bool = True):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.use_tls = use_tls

    def send_price_alert(self, to_email: str, product_title: str, 
                         current_price: float, target_price: float, 
                         product_url: str) -> bool:
        subject = f"Preco Baixo! {product_title[:50]}..."
        
        body = f"""
        <html>
        <body>
            <h2>Alerta de Preco Amazon!</h2>
            <p>O preco do produto esta abaixo do seu limite!</p>
            
            <h3>Produto: {product_title}</h3>
            <p><strong>Preco atual:</strong> R$ {current_price:.2f}</p>
            <p><strong>Preco alvo:</strong> R$ {target_price:.2f}</p>
            <p><strong>Economia:</strong> R$ {target_price - current_price:.2f}</p>
            
            <p><a href="{product_url}">Ver produto na Amazon</a></p>
            
            <p style="color: gray; font-size: 12px;">
                Monitoramento realizado em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
            </p>
        </body>
        </html>
        """
        
        return self._send_email(to_email, subject, body, html=True)

    def _send_email(self, to_email: str, subject: str, body: str, 
                    html: bool = False) -> bool:
        try:
            msg = MIMEMultipart('alternative')
            msg['From'] = self.username
            msg['To'] = to_email
            msg['Subject'] = subject
            
            mime_type = 'html' if html else 'plain'
            msg.attach(MIMEText(body, mime_type))
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.username, self.password)
                server.sendmail(self.username, to_email, msg.as_string())
            
            logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error: {e}")
            return False
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False


class PriceMonitor:
    def __init__(self, scraper, notifier):
        self.scraper = scraper
        self.notifier = notifier

    def check_price(self, url: str, target_price: float, 
                    notify_email: str) -> dict:
        result = {
            'url': url,
            'target_price': target_price,
            'current_price': None,
            'product_title': None,
            'below_target': False,
            'email_sent': False
        }
        
        product_title = self.scraper.get_product_title(url)
        current_price = self.scraper.get_price(url)
        
        result['product_title'] = product_title
        result['current_price'] = current_price
        
        if current_price is None:
            logger.error("Could not fetch price")
            return result
        
        result['below_target'] = current_price < target_price
        
        if result['below_target']:
            logger.info(f"Price {current_price} is below target {target_price}")
            if notify_email and self.notifier:
                self.notifier.send_price_alert(
                    to_email=notify_email,
                    product_title=product_title or "Produto Amazon",
                    current_price=current_price,
                    target_price=target_price,
                    product_url=url
                )
                result['email_sent'] = True
        
        return result
