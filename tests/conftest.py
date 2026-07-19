from unittest.mock import MagicMock, patch

import pytest

from scraper import AmazonPriceScraper


@pytest.fixture
def mock_driver():
    driver = MagicMock()
    driver.execute_script.return_value = 'complete'
    driver.page_source = ''
    return driver


@pytest.fixture
def scraper(mock_driver):
    with patch('scraper.webdriver.Chrome', return_value=mock_driver):
        instance = AmazonPriceScraper(headless=True)
    yield instance
