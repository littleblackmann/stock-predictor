"""Offline upgrade, metadata recovery and account-preservation regressions."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_home = tempfile.TemporaryDirectory(prefix='stock-catalog-test-')
os.environ['LOCALAPPDATA'] = _home.name
os.environ['QT_QPA_PLATFORM'] = 'offscreen'

from data import model_catalog as catalog


def snapshot(stamp, model_id):
    return {'updated_at': stamp, 'models': [{'id': model_id, 'name': model_id,
            'input_price': .1, 'output_price': .5, 'context_length': 100000,
            'supported_parameters': ['response_format', 'tools']}]}


class CatalogRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cache = Path(self.tmp.name) / 'cache.json'
        self.bundled = Path(self.tmp.name) / 'bundled.json'
        self.patches = [patch.object(catalog, 'CACHE_PATH', self.cache),
                        patch.object(catalog, 'BUNDLED_PATH', self.bundled)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def save(self, path, stamp, model_id):
        path.write_text(json.dumps(snapshot(stamp, model_id)), encoding='utf-8')

    def test_old_cache_cannot_mask_new_bundled_catalog_or_rewrite_user_file(self):
        self.save(self.cache, '2026-10-04T00:00:00+08:00', 'retired/old')
        self.save(self.bundled, '2026-11-03T07:00:00+08:00', 'new/chat')
        original = self.cache.read_bytes()
        self.assertEqual(catalog.load_catalog()['models'][0]['id'], 'new/chat')
        self.assertEqual(self.cache.read_bytes(), original)

    def test_newer_manual_refresh_remains_preferred(self):
        self.save(self.cache, '2026-11-04T07:00:00+08:00', 'user/newer')
        self.save(self.bundled, '2026-11-03T07:00:00+08:00', 'bundled/chat')
        self.assertEqual(catalog.load_catalog()['models'][0]['id'], 'user/newer')

    def test_timestamp_offsets_compare_the_same_instant(self):
        self.save(self.cache, '2026-11-02T23:30:00Z', 'user/newer')
        self.save(self.bundled, '2026-11-03T07:00:00+08:00', 'bundled/chat')
        self.assertEqual(catalog.load_catalog()['models'][0]['id'], 'user/newer')

    def test_corrupt_cache_shapes_fall_back_without_crashing_settings(self):
        self.save(self.bundled, '2026-11-03T07:00:00+08:00', 'bundled/chat')
        for bad in ([], None, {'models': ['bad'], 'updated_at': 'now'},
                    {'models': [{'id': 'bad'}], 'updated_at': 'now'},
                    {**snapshot('2026-12-01', 'bad'), 'models': [{**snapshot('', 'bad')['models'][0], 'input_price': float('nan')}]},
                    {'models': {}, 'updated_at': 'now'}):
            with self.subTest(bad=bad):
                self.cache.write_text(json.dumps(bad), encoding='utf-8')
                self.assertEqual(catalog.load_catalog()['models'][0]['id'], 'bundled/chat')

    def test_missing_or_broken_files_return_empty_catalog(self):
        self.cache.write_text('{', encoding='utf-8')
        self.assertEqual(catalog.load_catalog(), {'updated_at': '', 'models': []})

    def test_missing_timestamp_has_lower_priority_than_dated_snapshot(self):
        self.save(self.cache, '', 'unknown/date')
        self.save(self.bundled, '2026-11-03T07:00:00+08:00', 'bundled/chat')
        self.assertEqual(catalog.load_catalog()['models'][0]['id'], 'bundled/chat')

    def test_invalid_public_rows_do_not_hide_valid_models_or_nonfinite_prices(self):
        valid = {'id': 'new/chat', 'architecture': {'input_modalities': ['text'], 'output_modalities': ['text']},
                 'pricing': {'prompt': '.0000001', 'completion': '.0000005'}}
        bad_prices = [{**valid, 'pricing': {'prompt': price, 'completion': '0'}}
                      for price in ('nan', 'Infinity', '-.1', None)]
        models = catalog.normalize_models([None, [], 'bad', {**valid, 'architecture': 'bad'},
            {**valid, 'pricing': []}, {**valid, 'id': 42}, *bad_prices, valid])
        self.assertEqual([m['id'] for m in models], ['new/chat'])

    def test_variable_pricing_notes_survive_public_metadata_and_menu(self):
        model = {'id': 'new/chat', 'architecture': {'input_modalities': ['text'], 'output_modalities': ['text']},
                 'pricing': {'prompt': '.0000001', 'completion': '.0000005',
                    'overrides': [{'utc_start': 100, 'utc_end': 1500}, {'min_prompt_tokens': 100000}]}}
        normalized = catalog.normalize_models([model])
        desc = catalog.menu_models({'models': normalized})[0][3]
        self.assertIn('分時費率', desc)
        self.assertIn('長上下文', desc)

    def test_failed_refresh_preserves_old_cache(self):
        self.save(self.cache, '2026-10-04T00:00:00+08:00', 'old/chat')
        original = self.cache.read_bytes()
        with patch.object(catalog, 'urlopen', side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                catalog.refresh_catalog()
        self.assertEqual(original, self.cache.read_bytes())

    def test_upgrade_preserves_retired_user_selection_and_api_key_on_save(self):
        from PySide6.QtWidgets import QApplication
        from ui.settings_dialog import SettingsDialog
        app = QApplication.instance() or QApplication([])
        self.save(self.cache, '2026-10-04T00:00:00+08:00', 'old/chat')
        self.save(self.bundled, '2026-11-03T07:00:00+08:00', 'new/chat')
        with patch('ui.settings_dialog.load_config', return_value={
                'openrouter_model': 'retired/user-chosen', 'openrouter_api_key': 'FAKE-TEST-NOT-A-KEY'}), \
                patch('ui.settings_dialog.save_config') as save:
            dlg = SettingsDialog()
            self.assertEqual(dlg.combo_model.currentData(), 'retired/user-chosen')
            self.assertGreaterEqual(dlg.combo_model.findData('new/chat'), 0)
            self.assertEqual(dlg.combo_model.findData('old/chat'), -1)
            dlg._on_save()
            self.assertEqual(save.call_args.args[0]['openrouter_model'], 'retired/user-chosen')
            self.assertEqual(save.call_args.args[0]['openrouter_api_key'], 'FAKE-TEST-NOT-A-KEY')
            dlg.close()


class FeaturedContractTests(unittest.TestCase):
    def test_featured_snapshot_supports_news_json_and_tools(self):
        models = {m['id']:m for m in json.loads(catalog.BUNDLED_PATH.read_text(encoding='utf-8'))['models']}
        for model_id in catalog.FEATURED:
            with self.subTest(model=model_id):
                self.assertTrue({'response_format', 'tools'} <= set(models[model_id]['supported_parameters']))


if __name__ == '__main__':
    unittest.main()
