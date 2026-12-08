from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import sync_stock_daily as sync
from stock_price_batches import read_daily_batch


def bars(close):
    return [
        {'t': stamp, 'o': close, 'h': close, 'l': close, 'c': close, 'v': 100}
        for stamp in (1761019200000, 1761105600000)
    ]


class BatchTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cache = Path(directory.name)
        self.latest = self.cache / '1d'
        for replacement in (
            patch.object(sync, 'MARKET_CACHE', self.cache),
            patch.object(sync.time, 'sleep'),
        ):
            replacement.start()
            self.addCleanup(replacement.stop)

    def download(self, fetch):
        with patch.object(sync, 'fetch_bars', side_effect=fetch), redirect_stdout(StringIO()):
            sync.sync_batch('mock-key')

    def test_repeated_download_updates_one_complete_batch(self):
        self.download(lambda *_: bars(10))
        first_manifest, first_data = read_daily_batch(self.latest)
        filenames = {entry.name for entry in self.latest.iterdir()}
        self.download(lambda *_: bars(11))
        second_manifest, second_data = read_daily_batch(self.latest)
        self.assertEqual(filenames, {'nbis.csv', 'crwv.csv', 'qqq.csv', 'manifest.json'})
        self.assertEqual({entry.name for entry in self.latest.iterdir()}, filenames)
        self.assertNotEqual(first_manifest['files'], second_manifest['files'])
        self.assertTrue(all(first_data[ticker] != content for ticker, content in second_data.items()))

    def test_missing_symbol_preserves_previous_batch(self):
        self.download(lambda *_: bars(10))
        previous = read_daily_batch(self.latest)
        with self.assertRaisesRegex(ValueError, 'QQQ'):
            self.download(lambda ticker, *_: [] if ticker == 'QQQ' else bars(11))
        self.assertEqual(read_daily_batch(self.latest), previous)

    def test_failed_promotion_restores_previous_batch(self):
        self.download(lambda *_: bars(10))
        previous = read_daily_batch(self.latest)
        rename = Path.rename

        def interrupt(path, target):
            if path.name == '.1d-staging':
                raise OSError('simulated promotion failure')
            return rename(path, target)

        with patch.object(Path, 'rename', interrupt), self.assertRaisesRegex(OSError, 'promotion failure'):
            self.download(lambda *_: bars(11))
        self.assertEqual(read_daily_batch(self.latest), previous)

    def test_restart_recovers_interrupted_rotation(self):
        self.download(lambda *_: bars(10))
        previous = read_daily_batch(self.latest)
        self.latest.rename(self.cache / '.1d-previous')
        (self.cache / '.1d-staging').mkdir()
        with self.assertRaisesRegex(ValueError, 'NBIS'):
            self.download(lambda *_: [])
        self.assertEqual(read_daily_batch(self.latest), previous)

    def test_reader_rejects_file_from_another_batch(self):
        self.download(lambda *_: bars(10))
        previous_qqq = (self.latest / 'qqq.csv').read_bytes()
        self.download(lambda *_: bars(11))
        (self.latest / 'qqq.csv').write_bytes(previous_qqq)
        with self.assertRaisesRegex(ValueError, 'QQQ.*哈希'):
            read_daily_batch(self.latest)


if __name__ == '__main__':
    unittest.main()
