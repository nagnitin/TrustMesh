"""Hosted demo must work without a shared server session."""
import unittest

from deploy.index import dataset, sales


class HostedDemoTests(unittest.TestCase):
    def test_independent_tabs(self):
        steps = [['step', None]] * 8
        history = [['reset/bad-work/1', None]]
        rejected = sales(history + steps)
        self.assertEqual(rejected.state, 'ACCEPTED')
        self.assertEqual(rejected.attempt, 2)
        other = sales([['stop', None]])
        self.assertEqual(other.state, 'STOPPED')
        self.assertEqual(sales(history + steps).attempt, 2)
        with self.assertRaises(ValueError):
            sales([['set_score', 1]])

    def test_file_history(self):
        source = b'Region,Sales\nNorth,3\nSouth,8\n'
        question = 'Sum Sales by Region'
        history = [[question, 'bad-work']]
        self.assertTrue(dataset(source, history, 0)['pending'])
        reply = dataset(source, history, 12)
        self.assertEqual(reply['network']['state'], 'ACCEPTED')
        self.assertEqual(reply['network']['decisions'][-1]['selected']['winner']['name'], 'Orion')
        learned = dataset(source, history+[[question,'normal']], 12)
        self.assertEqual(learned['network']['decisions'][0]['selected']['winner']['name'], 'Orion')
