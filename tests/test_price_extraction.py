"""Tests for AmazonPriceScraper's price parsing logic against realistic
Amazon.com.br markup, exercised through the public get_price() API with a
mocked Selenium driver.
"""
from bs4 import BeautifulSoup

CAPTCHA_HTML = '''
<html><body>
<form name="validateCaptcha"><input type="text"></form>
</body></html>
'''

SIMPLE_PRICE_HTML = '''
<span class="a-price">
  <span class="a-offscreen">R$ 19,90</span>
  <span aria-hidden="true">
    <span class="a-price-symbol">R$</span>
    <span class="a-price-whole">19</span><span class="a-price-fraction">90</span>
  </span>
</span>
'''

THOUSANDS_PRICE_HTML = '''
<span class="a-price">
  <span class="a-offscreen">R$ 1.234,56</span>
  <span aria-hidden="true">
    <span class="a-price-symbol">R$</span>
    <span class="a-price-whole">1.234</span><span class="a-price-fraction">56</span>
  </span>
</span>
'''

STRIKETHROUGH_AND_CURRENT_PRICE_HTML = '''
<span class="a-price a-text-price" data-a-strike="true">
  <span class="a-offscreen">R$ 39,90</span>
  <span aria-hidden="true">
    <span class="a-price-whole">39</span><span class="a-price-fraction">90</span>
  </span>
</span>
<span class="a-price">
  <span class="a-offscreen">R$ 25,10</span>
  <span aria-hidden="true">
    <span class="a-price-whole">25</span><span class="a-price-fraction">10</span>
  </span>
</span>
'''

OLD_STYLE_PRICE_HTML = '<span id="priceblock_ourprice">R$ 1.999,00</span>'

DEAL_PRICE_HTML = '<span id="priceblock_dealprice">R$ 7,50</span>'

NO_OFFSCREEN_PRICE_HTML = '''
<span class="a-price">
  <span aria-hidden="true">
    <span class="a-price-whole">1.050</span><span class="a-price-fraction">00</span>
  </span>
</span>
'''

NO_PRICE_HTML = '<html><body><div>Produto indisponivel no momento</div></body></html>'

TITLE_HTML = '<span id="productTitle"> Snickers Chocolate Dark 42g </span>'


def test_simple_price(scraper):
    scraper.driver.page_source = SIMPLE_PRICE_HTML
    assert scraper.get_price('https://example.com/product') == 19.90


def test_price_above_one_thousand_uses_thousands_separator(scraper):
    scraper.driver.page_source = THOUSANDS_PRICE_HTML
    assert scraper.get_price('https://example.com/product') == 1234.56


def test_strikethrough_price_is_ignored_in_favor_of_current_price(scraper):
    scraper.driver.page_source = STRIKETHROUGH_AND_CURRENT_PRICE_HTML
    assert scraper.get_price('https://example.com/product') == 25.10


def test_old_style_priceblock_ourprice(scraper):
    scraper.driver.page_source = OLD_STYLE_PRICE_HTML
    assert scraper.get_price('https://example.com/product') == 1999.00


def test_old_style_priceblock_dealprice(scraper):
    scraper.driver.page_source = DEAL_PRICE_HTML
    assert scraper.get_price('https://example.com/product') == 7.50


def test_price_without_offscreen_falls_back_to_whole_and_fraction(scraper):
    scraper.driver.page_source = NO_OFFSCREEN_PRICE_HTML
    assert scraper.get_price('https://example.com/product') == 1050.00


def test_no_price_found_returns_none(scraper):
    scraper.driver.page_source = NO_PRICE_HTML
    assert scraper.get_price('https://example.com/product') is None


def test_captcha_page_returns_none(scraper):
    scraper.driver.page_source = CAPTCHA_HTML
    assert scraper.get_price('https://example.com/product') is None


def test_get_price_returns_none_on_driver_exception(scraper):
    scraper.driver.get.side_effect = RuntimeError('network error')
    assert scraper.get_price('https://example.com/product') is None


def test_get_product_title(scraper):
    scraper.driver.page_source = TITLE_HTML
    assert scraper.get_product_title('https://example.com/product') == 'Snickers Chocolate Dark 42g'


def test_get_product_title_returns_none_on_captcha(scraper):
    scraper.driver.page_source = CAPTCHA_HTML
    assert scraper.get_product_title('https://example.com/product') is None


def test_get_product_title_returns_none_when_missing(scraper):
    scraper.driver.page_source = NO_PRICE_HTML
    assert scraper.get_product_title('https://example.com/product') is None


class TestParseBrlAmount:
    """Unit tests for the standalone BRL amount parser."""

    def test_simple_amount(self, scraper):
        assert scraper._parse_brl_amount('R$ 19,90') == 19.90

    def test_amount_with_thousands_separator(self, scraper):
        assert scraper._parse_brl_amount('R$ 1.234,56') == 1234.56

    def test_amount_without_decimal_part(self, scraper):
        assert scraper._parse_brl_amount('R$ 50') == 50.0

    def test_amount_with_no_digits_returns_none(self, scraper):
        assert scraper._parse_brl_amount('indisponivel') is None


class TestFindPriceContainer:
    """Unit tests for picking the current (non-strikethrough) price block."""

    def test_skips_strikethrough_container(self, scraper):
        soup = BeautifulSoup(STRIKETHROUGH_AND_CURRENT_PRICE_HTML, 'html.parser')
        container = scraper._find_price_container(soup)
        assert container.find('span', class_='a-offscreen').get_text() == 'R$ 25,10'

    def test_returns_none_when_no_price_container(self, scraper):
        soup = BeautifulSoup(NO_PRICE_HTML, 'html.parser')
        assert scraper._find_price_container(soup) is None
