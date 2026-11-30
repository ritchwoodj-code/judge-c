# Leakage scan

The judgec_preflight leakage detector scanned `case-files/expert-task-01/references` and found 8 PDF files with 36 pages.

The detector calls a page TEXT_LAYER at 20 or more extracted non-whitespace characters.
It calls a page VECTOR_GEOMETRY at 50 or more painted path operators, when the page has no text layer.
It calls every other page RASTER_ONLY.
The output holds counts and verdicts only, never extracted text.

## Verdicts per file

| File | Pages | TEXT_LAYER | VECTOR_GEOMETRY | RASTER_ONLY |
|---|---|---|---|---|
| Addendum_02_Summary.pdf | 4 | 4 | 0 | 0 |
| Cath_Lab_II_Bid_Drawings_Part1.pdf | 5 | 0 | 0 | 5 |
| Cath_Lab_II_Bid_Drawings_Part2.pdf | 3 | 0 | 0 | 3 |
| Cath_Lab_II_Bid_Drawings_Part3.pdf | 3 | 0 | 0 | 3 |
| Cath_Lab_II_Bid_Drawings_Part4.pdf | 3 | 0 | 0 | 3 |
| Cath_Lab_II_Bid_Drawings_Part5.pdf | 6 | 0 | 0 | 6 |
| Cath_Lab_II_Bid_Drawings_Part6.pdf | 7 | 0 | 0 | 7 |
| Cath_Lab_II_Bid_Drawings_Part7.pdf | 5 | 0 | 0 | 5 |
| All files | 36 | 4 | 0 | 32 |

## Pages

| File | Page | Text chars | Vector ops | Images | Verdict | Group | Error |
|---|---|---|---|---|---|---|---|
| Addendum_02_Summary.pdf | 1 | 981 | 0 | 0 | TEXT_LAYER | - | - |
| Addendum_02_Summary.pdf | 2 | 1302 | 0 | 0 | TEXT_LAYER | - | - |
| Addendum_02_Summary.pdf | 3 | 936 | 0 | 0 | TEXT_LAYER | - | - |
| Addendum_02_Summary.pdf | 4 | 840 | 0 | 0 | TEXT_LAYER | - | - |
| Cath_Lab_II_Bid_Drawings_Part1.pdf | 1 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part1.pdf | 2 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part1.pdf | 3 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part1.pdf | 4 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part1.pdf | 5 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part2.pdf | 1 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part2.pdf | 2 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part2.pdf | 3 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part3.pdf | 1 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part3.pdf | 2 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part3.pdf | 3 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part4.pdf | 1 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part4.pdf | 2 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part4.pdf | 3 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part5.pdf | 1 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part5.pdf | 2 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part5.pdf | 3 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part5.pdf | 4 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part5.pdf | 5 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part5.pdf | 6 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part6.pdf | 1 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part6.pdf | 2 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part6.pdf | 3 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part6.pdf | 4 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part6.pdf | 5 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part6.pdf | 6 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part6.pdf | 7 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part7.pdf | 1 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part7.pdf | 2 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part7.pdf | 3 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part7.pdf | 4 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |
| Cath_Lab_II_Bid_Drawings_Part7.pdf | 5 | 0 | 0 | 1 | RASTER_ONLY | G1 | - |

## Registered page groups

### G1

All 32 pages share media box [0 0 3024.48 2160.48] and image matrix [3024.48 0 0 2160.48 0 0].
The group holds these pages: Cath_Lab_II_Bid_Drawings_Part1.pdf p1, Cath_Lab_II_Bid_Drawings_Part1.pdf p2, Cath_Lab_II_Bid_Drawings_Part1.pdf p3, Cath_Lab_II_Bid_Drawings_Part1.pdf p4, Cath_Lab_II_Bid_Drawings_Part1.pdf p5, Cath_Lab_II_Bid_Drawings_Part2.pdf p1, Cath_Lab_II_Bid_Drawings_Part2.pdf p2, Cath_Lab_II_Bid_Drawings_Part2.pdf p3, Cath_Lab_II_Bid_Drawings_Part3.pdf p1, Cath_Lab_II_Bid_Drawings_Part3.pdf p2, Cath_Lab_II_Bid_Drawings_Part3.pdf p3, Cath_Lab_II_Bid_Drawings_Part4.pdf p1, Cath_Lab_II_Bid_Drawings_Part4.pdf p2, Cath_Lab_II_Bid_Drawings_Part4.pdf p3, Cath_Lab_II_Bid_Drawings_Part5.pdf p1, Cath_Lab_II_Bid_Drawings_Part5.pdf p2, Cath_Lab_II_Bid_Drawings_Part5.pdf p3, Cath_Lab_II_Bid_Drawings_Part5.pdf p4, Cath_Lab_II_Bid_Drawings_Part5.pdf p5, Cath_Lab_II_Bid_Drawings_Part5.pdf p6, Cath_Lab_II_Bid_Drawings_Part6.pdf p1, Cath_Lab_II_Bid_Drawings_Part6.pdf p2, Cath_Lab_II_Bid_Drawings_Part6.pdf p3, Cath_Lab_II_Bid_Drawings_Part6.pdf p4, Cath_Lab_II_Bid_Drawings_Part6.pdf p5, Cath_Lab_II_Bid_Drawings_Part6.pdf p6, Cath_Lab_II_Bid_Drawings_Part6.pdf p7, Cath_Lab_II_Bid_Drawings_Part7.pdf p1, Cath_Lab_II_Bid_Drawings_Part7.pdf p2, Cath_Lab_II_Bid_Drawings_Part7.pdf p3, Cath_Lab_II_Bid_Drawings_Part7.pdf p4, Cath_Lab_II_Bid_Drawings_Part7.pdf p5.
The detector multiplies 32 pages by 31 other pages for 992 ordered pairs.
It halves 992 ordered pairs to get 496 registered pairs.

The detector found 496 registered pairs in total.
