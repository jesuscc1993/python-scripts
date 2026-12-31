import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from generate_size_report import (
  format_size,
  generate_report,
  process_parent_folder,
)
from mtfs import read_metadata


class TestGenerateSizeReport(unittest.TestCase):
  def test_generate_report_omits_unused_sections_and_headings(self):
    volume_report = generate_report(
      [(10, 'Volume Manga', 100)],
      [],
    )
    chapter_report = generate_report(
      [],
      [(5, 'Chapter Manga', 50)],
    )
    empty_report = generate_report([], [])

    self.assertNotIn('## By volume', volume_report)
    self.assertNotIn('## By chapter', volume_report)
    self.assertIn('| Volume Manga |', volume_report)

    self.assertNotIn('## By volume', chapter_report)
    self.assertNotIn('## By chapter', chapter_report)
    self.assertIn('| Chapter Manga |', chapter_report)

    self.assertNotIn('## By volume', empty_report)
    self.assertNotIn('## By chapter', empty_report)

  def test_writes_sizes_to_metadata_and_sorts_report_tables(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      parent_dir = os.path.join(temp_dir, 'library')
      output_dir = os.path.join(temp_dir, 'output')
      os.makedirs(parent_dir)
      manga_dir = os.path.join(parent_dir, 'Manga')
      volume_dir = os.path.join(manga_dir, 'Vol. 01')
      second_volume_dir = os.path.join(manga_dir, 'Vol. 02')
      chapter_dir = os.path.join(manga_dir, 'Ch. 001')
      larger_manga_dir = os.path.join(parent_dir, 'Larger Manga')
      larger_volume_one = os.path.join(larger_manga_dir, 'Vol. 01')
      larger_volume_two = os.path.join(larger_manga_dir, 'Vol. 02')
      chapters_dir = os.path.join(parent_dir, 'Chapters')
      chapter_one = os.path.join(chapters_dir, 'Ch. 001')
      chapter_two = os.path.join(chapters_dir, 'Ch. 002')
      smaller_chapters_dir = os.path.join(parent_dir, 'Smaller Chapters')
      smaller_chapter_one = os.path.join(smaller_chapters_dir, 'Ch. 001')
      smaller_chapter_two = os.path.join(smaller_chapters_dir, 'Ch. 002')
      os.makedirs(volume_dir)
      os.makedirs(second_volume_dir)
      os.makedirs(chapter_dir)
      os.makedirs(larger_volume_one)
      os.makedirs(larger_volume_two)
      os.makedirs(chapter_one)
      os.makedirs(chapter_two)
      os.makedirs(smaller_chapter_one)
      os.makedirs(smaller_chapter_two)
      write_bytes(os.path.join(volume_dir, 'page.jpg'), 3)
      write_bytes(os.path.join(second_volume_dir, 'page.jpg'), 5)
      write_bytes(os.path.join(chapter_dir, 'page.jpg'), 7)
      write_bytes(os.path.join(manga_dir, 'Ch. 002.cbz'), 5)
      write_bytes(os.path.join(larger_volume_one, 'page.jpg'), 10)
      write_bytes(os.path.join(larger_volume_two, 'page.jpg'), 20)
      write_bytes(os.path.join(chapter_one, 'page.jpg'), 8)
      write_bytes(os.path.join(chapter_two, 'page.jpg'), 6)
      write_bytes(os.path.join(smaller_chapter_one, 'page.jpg'), 2)
      write_bytes(os.path.join(smaller_chapter_two, 'page.jpg'), 4)

      with (
        patch('generate_size_report.os.startfile'),
        patch('generate_size_report.OUTPUT_DIR_PATH', output_dir),
      ):
        process_parent_folder(parent_dir)

      report_path = os.path.join(output_dir, 'manga', 'size_report.md')
      with open(report_path, encoding='utf-8') as report_file:
        report = report_file.read()

      self.assertIn('<title>Manga Size Report</title>', report)
      self.assertIn('# Manga Size Report', report)
      self.assertIn('## By volume', report)
      self.assertIn('## By chapter', report)
      self.assertIn(
        '| Folder | Avg. vol. size | Total size | % of total |',
        report,
      )
      self.assertIn(
        '| Folder | Avg. ch. size | Total size | % of total |',
        report,
      )
      self.assertIsInstance(read_metadata(manga_dir)['size'], int)
      self.assertEqual(read_metadata(manga_dir)['size_per_vol'], 4)
      self.assertNotIn('size_per_ch', read_metadata(manga_dir))
      self.assertEqual(read_metadata(volume_dir)['size'], 3)
      self.assertEqual(read_metadata(second_volume_dir)['size'], 5)
      self.assertEqual(read_metadata(chapter_dir)['size'], 7)
      self.assertEqual(read_metadata(chapters_dir)['size_per_ch'], 7)
      self.assertEqual(
        read_metadata(larger_manga_dir)['size_per_vol'],
        15,
      )
      self.assertEqual(
        read_metadata(smaller_chapters_dir)['size_per_ch'],
        3,
      )
      manga_total_size = read_metadata(manga_dir)['size']
      all_total_sizes = sum(
        read_metadata(folder)['size']
        for folder in (
          manga_dir,
          larger_manga_dir,
          chapters_dir,
          smaller_chapters_dir,
        )
      )
      manga_percent = manga_total_size / all_total_sizes * 100
      self.assertIn(
        f'| Manga | 4.00 B | {format_size(manga_total_size)} | '
        f'{manga_percent:.2f}% |',
        report,
      )
      volume_table, chapter_table = report.split('## By chapter')
      self.assertLess(
        volume_table.index('| Larger Manga |'),
        volume_table.index('| Manga |'),
      )
      self.assertLess(
        chapter_table.index('| Chapters |'),
        chapter_table.index('| Smaller Chapters |'),
      )

      write_bytes(os.path.join(volume_dir, 'page.jpg'), 13)
      with (
        patch('generate_size_report.os.startfile'),
        patch('generate_size_report.OUTPUT_DIR_PATH', output_dir),
      ):
        process_parent_folder(parent_dir)

      self.assertEqual(read_metadata(manga_dir)['size_per_vol'], 4)
      self.assertEqual(read_metadata(volume_dir)['size'], 3)


def write_bytes(
  file_path: str,
  size: int,
):
  with open(file_path, 'wb') as output_file:
    output_file.write(b'x' * size)


if __name__ == '__main__':
  unittest.main()
