"""Cross-market timing checks for monthly maintenance; synthetic prices only."""
import unittest

import numpy as np
import pandas as pd

from features.feature_engineer import FeatureEngineer


class CrossMarketCausalityTests(unittest.TestCase):
    def test_us_close_is_not_available_on_the_same_taiwan_session(self):
        raw = pd.DataFrame({'Close': [10., 11.]}, index=pd.to_datetime(['2026-11-02', '2026-11-03']))
        us = pd.DataFrame({'Close': [90., 100., 120.]},
                          index=pd.to_datetime(['2026-10-29', '2026-10-30', '2026-11-02']))
        result = FeatureEngineer()._build_us_overnight(raw, {'^GSPC': us})
        self.assertAlmostEqual(result['sp500_return'].iloc[0], np.log(100 / 90))
        self.assertAlmostEqual(result['sp500_return'].iloc[1], np.log(120 / 100))

    def test_adding_future_us_and_tw_prices_does_not_rewrite_past_features(self):
        rng = np.random.default_rng(6)
        close = 100 * np.exp(np.cumsum(rng.normal(0, .01, 650)))
        frame = pd.DataFrame({'Open': close, 'High': close * 1.02, 'Low': close * .98,
                              'Close': close, 'Volume': rng.integers(10000, 90000, len(close))},
                             index=pd.bdate_range('2022-01-03', periods=len(close)))
        us = {'^GSPC': frame[['Close']] * 30, '^SOX': frame[['Close']] * 20, '^VIX': frame[['Close']] / 5}
        a = FeatureEngineer().build_features(frame.iloc[:500], us_data={k:v.iloc[:500] for k,v in us.items()}, include_latest=True)
        b = FeatureEngineer().build_features(frame, us_data=us, include_latest=True)
        cols = [col for col in a if col != 'label']
        pd.testing.assert_frame_equal(a[cols], b.loc[a.index, cols])


if __name__ == '__main__':
    unittest.main()
