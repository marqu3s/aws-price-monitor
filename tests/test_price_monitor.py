from unittest.mock import MagicMock

from scraper import AmazonPriceScraper, EmailNotifier, PriceMonitor


def make_monitor(current_price, product_title='Produto Teste'):
    scraper = MagicMock(spec=AmazonPriceScraper)
    scraper.get_price.return_value = current_price
    scraper.get_product_title.return_value = product_title
    notifier = MagicMock(spec=EmailNotifier)
    notifier.send_price_alert.return_value = True
    return PriceMonitor(scraper, notifier), scraper, notifier


def test_price_below_target_sends_alert():
    monitor, scraper, notifier = make_monitor(current_price=2.50)

    result = monitor.check_price(
        url='https://example.com/product',
        target_price=3.00,
        notify_email='user@example.com',
    )

    assert result['below_target'] is True
    assert result['email_sent'] is True
    notifier.send_price_alert.assert_called_once_with(
        to_email='user@example.com',
        product_title='Produto Teste',
        current_price=2.50,
        target_price=3.00,
        product_url='https://example.com/product',
    )


def test_price_above_target_does_not_send_alert():
    monitor, scraper, notifier = make_monitor(current_price=5.00)

    result = monitor.check_price(
        url='https://example.com/product',
        target_price=3.00,
        notify_email='user@example.com',
    )

    assert result['below_target'] is False
    assert result['email_sent'] is False
    notifier.send_price_alert.assert_not_called()


def test_price_equal_to_target_does_not_send_alert():
    monitor, scraper, notifier = make_monitor(current_price=3.00)

    result = monitor.check_price(
        url='https://example.com/product',
        target_price=3.00,
        notify_email='user@example.com',
    )

    assert result['below_target'] is False
    notifier.send_price_alert.assert_not_called()


def test_price_not_found_skips_comparison_and_alert():
    monitor, scraper, notifier = make_monitor(current_price=None)

    result = monitor.check_price(
        url='https://example.com/product',
        target_price=3.00,
        notify_email='user@example.com',
    )

    assert result['current_price'] is None
    assert result['below_target'] is False
    assert result['email_sent'] is False
    notifier.send_price_alert.assert_not_called()


def test_no_notify_email_skips_alert_even_if_below_target():
    monitor, scraper, notifier = make_monitor(current_price=1.00)

    result = monitor.check_price(
        url='https://example.com/product',
        target_price=3.00,
        notify_email=None,
    )

    assert result['below_target'] is True
    assert result['email_sent'] is False
    notifier.send_price_alert.assert_not_called()


def test_missing_product_title_falls_back_to_default_in_alert():
    monitor, scraper, notifier = make_monitor(current_price=1.00, product_title=None)

    monitor.check_price(
        url='https://example.com/product',
        target_price=3.00,
        notify_email='user@example.com',
    )

    notifier.send_price_alert.assert_called_once()
    assert notifier.send_price_alert.call_args.kwargs['product_title'] == 'Produto Amazon'
