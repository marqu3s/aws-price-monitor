import smtplib
from unittest.mock import MagicMock, patch

from scraper import EmailNotifier


def make_notifier():
    return EmailNotifier(
        smtp_server='smtp.example.com',
        smtp_port=587,
        username='bot@example.com',
        password='secret',
    )


def test_send_price_alert_success():
    notifier = make_notifier()
    mock_smtp = MagicMock()
    with patch('scraper.smtplib.SMTP', return_value=mock_smtp) as smtp_cls:
        mock_smtp.__enter__.return_value = mock_smtp
        result = notifier.send_price_alert(
            to_email='user@example.com',
            product_title='Snickers Dark',
            current_price=2.50,
            target_price=3.00,
            product_url='https://example.com/product',
        )

    assert result is True
    smtp_cls.assert_called_once_with('smtp.example.com', 587)
    mock_smtp.starttls.assert_called_once()
    mock_smtp.login.assert_called_once_with('bot@example.com', 'secret')
    assert mock_smtp.sendmail.call_count == 1
    sent_to = mock_smtp.sendmail.call_args[0][1]
    assert sent_to == 'user@example.com'


def test_send_price_alert_without_tls():
    notifier = EmailNotifier(
        smtp_server='smtp.example.com',
        smtp_port=25,
        username='bot@example.com',
        password='secret',
        use_tls=False,
    )
    mock_smtp = MagicMock()
    with patch('scraper.smtplib.SMTP', return_value=mock_smtp):
        mock_smtp.__enter__.return_value = mock_smtp
        notifier.send_price_alert(
            to_email='user@example.com',
            product_title='Snickers Dark',
            current_price=2.50,
            target_price=3.00,
            product_url='https://example.com/product',
        )

    mock_smtp.starttls.assert_not_called()


def test_send_price_alert_smtp_failure_returns_false():
    notifier = make_notifier()
    mock_smtp = MagicMock()
    with patch('scraper.smtplib.SMTP', return_value=mock_smtp):
        mock_smtp.__enter__.return_value = mock_smtp
        mock_smtp.login.side_effect = smtplib.SMTPAuthenticationError(535, b'bad credentials')
        result = notifier.send_price_alert(
            to_email='user@example.com',
            product_title='Snickers Dark',
            current_price=2.50,
            target_price=3.00,
            product_url='https://example.com/product',
        )

    assert result is False
