"""Year-specific TWSE requests and fail-safe trading-session recovery."""
import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

_home = tempfile.TemporaryDirectory(prefix='stock-calendar-test-')
os.environ['LOCALAPPDATA'] = _home.name
os.environ['QT_QPA_PLATFORM'] = 'offscreen'

from data import holiday_checker as calendar


class FixedDate(date):
    @classmethod
    def today(cls):
        return cls(2026, 12, 3)


class CalendarRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'holidays.json'
        self.patches = [patch.object(calendar, 'CACHE_PATH', self.path),
                        patch.object(calendar, 'date', FixedDate)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def save(self, updated='2026-12-03', holidays=None):
        holidays = holidays or {'2026-01-01': 'new year', '2027-01-01': 'new year'}
        self.path.write_text(json.dumps({'updated': updated, 'holidays': list(holidays),
                                        'holiday_names': holidays}), encoding='utf-8')

    def test_api_uses_documented_date_parameter_and_only_requested_year(self):
        response = MagicMock()
        response.json.return_value = {'stat': 'ok', 'data': [
            ['2026-01-01', 'New Year', 'closed'],
            ['2026-01-02', '開始交易日', 'open'],
            ['2027-01-01', 'wrong year', 'closed']]}
        with patch('requests.get', return_value=response) as get:
            result = calendar.TradingCalendar()._fetch_twse_holidays(2026)
        self.assertEqual(get.call_args.kwargs['params'], {'response': 'json', 'date': '20260101'})
        self.assertEqual(result, {'2026-01-01': 'New Year'})

    def test_server_default_year_is_not_accepted_for_another_year(self):
        response = MagicMock()
        response.json.return_value = {'stat': 'OK', 'data': [['2027-01-01', 'New Year', 'closed']]}
        with patch('requests.get', return_value=response):
            self.assertEqual(calendar.TradingCalendar()._fetch_twse_holidays(2026), {})

    def test_recent_cache_with_only_one_year_is_not_fresh(self):
        self.save(holidays={'2027-01-01': 'only upcoming year'})
        self.assertFalse(calendar.TradingCalendar()._is_cache_fresh())

    def test_future_dated_cache_is_not_fresh(self):
        self.save(updated='2026-12-20')
        self.assertFalse(calendar.TradingCalendar()._is_cache_fresh())

    def test_partial_year_failure_uses_real_packaged_fallback_for_full_next_year(self):
        cal = calendar.TradingCalendar()
        with patch.object(cal, '_fetch_twse_holidays', side_effect=[{'2026-01-01': 'official name'}, {}]):
            cal.refresh()
        self.assertTrue(cal.is_holiday(date(2027, 1, 1)))
        self.assertTrue(cal.is_holiday(date(2026, 12, 25)))
        self.assertEqual(cal.next_trading_day_after(date(2026, 12, 31)), date(2027, 1, 4))
        self.assertEqual(cal.get_holiday_name(date(2026, 1, 1)), 'official name')
        self.assertTrue(cal._is_cache_fresh())

    def test_both_sources_fail_without_overwriting_old_cache(self):
        self.save(updated='2026-11-01')
        before = self.path.read_bytes()
        cal = calendar.TradingCalendar()
        with patch.object(cal, '_fetch_twse_holidays', return_value={}), \
                patch.object(cal, '_fallback_refresh', return_value=False):
            cal.refresh()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(cal._is_cache_fresh())
        self.assertTrue(cal.is_holiday(date(2027, 1, 1)))

    def test_unknown_target_year_is_not_guessed_as_weekday_trading(self):
        cal = calendar.TradingCalendar()
        cal._holiday_set = {'2026-01-01'}
        with self.assertRaisesRegex(ValueError, '2027'):
            cal.next_trading_day_after(date(2026, 12, 31))

    def test_complete_official_refresh_preserves_historical_years(self):
        self.save(updated='2026-11-01', holidays={'2025-01-01': 'history', '2026-12-24': 'obsolete'})
        cal = calendar.TradingCalendar()
        with patch.object(cal, '_fetch_twse_holidays', side_effect=[
                {'2026-01-01': 'current'}, {'2027-01-01': 'next'}]), \
                patch.object(cal, '_fallback_refresh') as fallback:
            cal.refresh()
        fallback.assert_not_called()
        self.assertTrue(cal.is_holiday(date(2025, 1, 1)))
        self.assertFalse(cal.is_holiday(date(2026, 12, 24)))
        self.assertTrue(cal._is_cache_fresh())


class PredictionEntryTests(unittest.TestCase):
    def test_weekend_tomorrow_does_not_block_engine_session_selection(self):
        from ui.main_window import MainWindow
        window = MagicMock()
        window.input_symbol.text.return_value = '0050.TW'
        with patch('data.holiday_checker.get_calendar') as get:
            get.return_value.get_tomorrow_status.return_value = {'is_trading': False}
            MainWindow._on_predict_clicked(window)
        get.assert_not_called()
        window._start_prediction.assert_called_once_with('0050.TW', retrain=False)
        window._show_market_closed_dialog.assert_not_called()

    def test_empty_symbol_still_does_not_start_analysis(self):
        from ui.main_window import MainWindow
        window = MagicMock()
        window.input_symbol.text.return_value = ' '
        MainWindow._on_predict_clicked(window)
        window._start_prediction.assert_not_called()
        window._show_status.assert_called_once()


if __name__ == '__main__':
    unittest.main()
