import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from merge_split_chapters import process_parent_folder


class TestMergeSplitChapters(unittest.TestCase):
  @patch('merge_split_chapters.logger.success')
  def test_merges_any_number_of_parts_into_a_new_sequential_folder(
    self,
    _logger_success,
  ):
    with tempfile.TemporaryDirectory() as parent_folder:
      part_folders = [
        os.path.join(
          parent_folder,
          '[0036] Ch. 018 - Episode 18 (Part 1) (Official)',
        ),
        os.path.join(
          parent_folder,
          '[0037] Ch. 018.1 - Episode 18 (Part 2) (Official)',
        ),
        os.path.join(
          parent_folder,
          '[0038] Ch. 018.2 - Episode 18 (Part 3) (Official)',
        ),
      ]

      for folder in part_folders:
        os.makedirs(folder)
        for file_name in ('001.jpg', '002.jpg'):
          with open(os.path.join(folder, file_name), 'wb'):
            pass

      process_parent_folder(parent_folder)

      output_folder = os.path.join(
        parent_folder, 'Ch. 018 - Episode 18 (Official)'
      )
      self.assertEqual(
        sorted(os.listdir(output_folder)),
        [
          '001.jpg',
          '002.jpg',
          '003.jpg',
          '004.jpg',
          '005.jpg',
          '006.jpg',
        ],
      )
      self.assertTrue(
        all(not os.path.exists(folder) for folder in part_folders)
      )

  def test_output_folder_conflict_preserves_all_original_folders(self):
    with tempfile.TemporaryDirectory() as parent_folder:
      part_one = os.path.join(
        parent_folder, '[0036] Ch. 018 - Episode 18 (Part 1) (Official)'
      )
      part_two = os.path.join(
        parent_folder, '[0037] Ch. 018.1 - Episode 18 (Part 2) (Official)'
      )
      output_folder = os.path.join(
        parent_folder, 'Ch. 018 - Episode 18 (Official)'
      )
      os.makedirs(part_one)
      os.makedirs(part_two)
      os.makedirs(output_folder)
      with open(os.path.join(part_one, '001.jpg'), 'wb'):
        pass
      with open(os.path.join(part_two, '002.jpg'), 'wb'):
        pass

      with self.assertRaises(FileExistsError):
        process_parent_folder(parent_folder)

      self.assertEqual(sorted(os.listdir(part_one)), ['001.jpg'])
      self.assertEqual(sorted(os.listdir(part_two)), ['002.jpg'])
      self.assertTrue(os.path.exists(part_two))

  @patch('merge_split_chapters.logger.success')
  def test_index_prefix_is_optional_and_unmarked_folders_are_skipped(
    self,
    _logger_success,
  ):
    with tempfile.TemporaryDirectory() as parent_folder:
      part_one = os.path.join(parent_folder, 'Ch.019 Pt. 1')
      part_two = os.path.join(parent_folder, 'Ch.019.1 Pt.1')
      unrelated_folder = os.path.join(parent_folder, 'Ch.020 Extra')
      os.makedirs(part_one)
      os.makedirs(part_two)
      os.makedirs(unrelated_folder)

      for folder, file_name in ((part_one, '001.jpg'), (part_two, '001.jpg')):
        with open(os.path.join(folder, file_name), 'wb'):
          pass

      process_parent_folder(parent_folder)

      output_folder = os.path.join(parent_folder, 'Ch.019')
      self.assertEqual(
        sorted(os.listdir(output_folder)), ['001.jpg', '002.jpg']
      )
      self.assertTrue(os.path.isdir(unrelated_folder))
      self.assertTrue(os.path.isdir(output_folder))

  @patch('merge_split_chapters.logger.success')
  @patch('merge_split_chapters.logger.trace')
  def test_logs_trace_when_no_split_chapters_are_found(
    self,
    logger_trace,
    _logger_success,
  ):
    with tempfile.TemporaryDirectory() as parent_folder:
      process_parent_folder(parent_folder)

    logger_trace.assert_called_once()
    self.assertIn('No split chapters found', logger_trace.call_args.args[0])


if __name__ == '__main__':
  unittest.main()
