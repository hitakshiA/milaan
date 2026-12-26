# Evaluation run

2026-12-26 04:14 UTC, gpu quick

Reader: tuned. Weights: patram d0472bbcc8c8, finder a18148db83b6, search/Nemotron-3.5-Embed-1B-BF16 983294872143, search/Nemotron-3.5-Rerank-1B-BF16 674112f75153. The city bills were not read anew in this run (that is `gpu city`).

| Step | How | Seconds | Log |
|---|---|---|---|
| The sample files against their keys | counted again | 36 | logs/samples.txt |
| Handwritten numbers and tables of old weather books | read anew and counted again | 0 | logs/handwriting.txt |
| Questions that need a sum | counted again | 1 | logs/worked.txt |
| The school file after a person has answered | counted again | 39 | logs/person.txt |
| Till receipts (CORD): which figures may be used without a person, and piles of receipts | read anew | 88 | logs/receipts.txt |
| Bills of the city of Bengaluru, blind tests | quoted | 3 | logs/city.txt |
| Search in 210 and among 8,561 pages (OHR-Bench) | left out |  | logs/search.txt |
| Reading Hindi, Marathi and English | read anew and counted again | 2 | logs/languages.txt |
| Damaged pages and hidden orders | left out |  | logs/damage.txt |
| Reading times and what an office pays a month | left out |  | logs/cost.txt |
| The file for the Quality screen | left out |  | logs/quality.txt |

| Numbers | How many | Reader | How |
|---|---|---|---|
| school, town, village, freight | 36 | tuned | counted again |
| handwriting.published | 10 | published | counted again |
| handwriting.tuned | 10 | tuned | read anew |
| handwriting.fp8 | 10 | fp8 | counted again |
| handwriting.4bit | 10 | 4bit | counted again |
| handwriting.tuned_less_published | 1 | tuned less published | tuned read anew, the other counted again |
| worked_questions | 4 | tuned | counted again |
| with_person | 26 | tuned | counted again |
| receipts, piles, piles_held | 79 | tuned | read anew |
| city.first.blind, city.first.now, city.second.blind, city.second.now, city.third.tuned, city.third.now, city.loose.now | 700 | tuned | quoted |
| city.first.published, city.third.published, city.third.published_now | 349 | published | quoted |
| city.first.both, city.third.both, city.third.both_now | 352 | both | quoted |
| city.first.published_less_now, city.third.published_less_now, city.third.published_less_tuned, city.third.published_now_less_now | 8 | published less tuned | quoted |
| city.first.both_less_published, city.third.both_less_published, city.third.both_now_less_published_now | 6 | both less published | quoted |
| city.first.both_less_now, city.third.both_less_now, city.third.both_less_tuned, city.third.both_now_less_now | 8 | both less tuned | quoted |
| city.first.blind.holds_looked_up, city.second.blind.holds_looked_up, city.second.now.holds_looked_up, city.third.tuned.holds_looked_up, city.third.both.holds_looked_up, city.lot, city.first.blind.drawn_by_lot, city.first.both.drawn_by_lot, city.second.blind.drawn_by_lot, city.second.now.drawn_by_lot, city.third.both.drawn_by_lot, city.third.both_now.drawn_by_lot | 112 | looked up on the pages by AI assistants | quoted |
| languages.published | 52 | published | counted again |
| languages.tuned | 52 | tuned | read anew |

1825 numbers, 1744 the same as published, 81 different, 0 not published under this name. Only some steps ran, so what is missing was not looked at.

| Number | Published | This run |
|---|---|---|
| handwriting.tuned.right | 537 | 536 |
| handwriting.tuned.right_of_new_collections | 125 | 124 |
| handwriting.tuned.found | 2872 | 2871 |
| handwriting.tuned_less_published | [0.2296, 0.1835, 0.2778] | [0.2278, 0.1815, 0.2758] |
| receipts.dev.in_no_reading | 483 | 476 |
| receipts.dev.right_first_reading | 0.9012173471975653 | 0.9031194521937611 |
| receipts.dev.proof.accepted | 4031 | 4040 |
| receipts.dev.proof.share | 0.511159015977682 | 0.5123002789753994 |
| receipts.dev.proof.error | 0.0032250062019350038 | 0.0032178217821782176 |
| receipts.dev.three_agree.accepted | 6880 | 6902 |
| receipts.dev.three_agree.wrong | 124 | 125 |
| receipts.dev.three_agree.share | 0.8724321582551356 | 0.8752219122495561 |
| receipts.dev.three_agree.error | 0.01802325581395349 | 0.018110692552883223 |
| receipts.dev.beside_the_key.read | 2236 | 2232 |
| receipts.dev.beside_the_key.proof | 923 | 928 |
| receipts.dev.beside_the_key.proof, and it stands on the receipt | 922 | 927 |
| receipts.dev.confidence.accepted | 3340 | 3337 |
| receipts.dev.confidence.wrong | 19 | 18 |
| receipts.dev.confidence.share | 0.4235353791529292 | 0.4231549581536901 |
| receipts.dev.confidence.error | 0.005688622754491018 | 0.005394066526820497 |
| receipts.dev.agree_and_threshold.accepted | 5395 | 5078 |
| receipts.dev.agree_and_threshold.wrong | 32 | 25 |
| receipts.dev.agree_and_threshold.share | 0.6841237636317524 | 0.6439259447121481 |
| receipts.dev.agree_and_threshold.error | 0.005931417979610751 | 0.004923198109491926 |
| receipts.dev.accepted.wrong | 39 | 38 |
| receipts.dev.accepted.error | 0.006259027443428021 | 0.0060985395602632005 |
| receipts.held.in_no_reading | 77 | 76 |
| receipts.held.right_first_reading | 0.9246724890829694 | 0.9241266375545851 |
| receipts.held.proof.accepted | 915 | 909 |
| receipts.held.proof.share | 0.49945414847161573 | 0.49617903930131 |
| receipts.held.proof.error | 0.001092896174863388 | 0.0011001100110011 |
| receipts.held.three_agree.accepted | 1639 | 1631 |
| receipts.held.three_agree.share | 0.894650655021834 | 0.8902838427947598 |
| receipts.held.three_agree.error | 0.019524100061012812 | 0.019619865113427344 |
| receipts.held.beside_the_key.read | 533 | 535 |
| receipts.held.beside_the_key.proof | 215 | 217 |
| receipts.held.beside_the_key.proof, and it stands on the receipt | 215 | 217 |
| receipts.held.confidence.accepted | 783 | 785 |
| receipts.held.confidence.share | 0.42740174672489084 | 0.4284934497816594 |
| receipts.held.confidence.error | 0.006385696040868455 | 0.006369426751592357 |
| receipts.held.agree_and_threshold.accepted | 1246 | 1159 |
| receipts.held.agree_and_threshold.wrong | 4 | 3 |
| receipts.held.agree_and_threshold.share | 0.6801310043668122 | 0.63264192139738 |
| receipts.held.agree_and_threshold.error | 0.0032102728731942215 | 0.0025884383088869713 |
| receipts.held.accepted.accepted | 1433 | 1425 |
| receipts.held.accepted.share | 0.7822052401746725 | 0.7778384279475983 |
| receipts.held.accepted.error | 0.0027913468248429866 | 0.002807017543859649 |
| piles.5.one_reading | 0.774 | 0.78625 |
| piles.5.asked | 2.487 | 2.50525 |
| piles.10.one_reading | 0.576 | 0.59925 |
| piles.10.asked | 5.04725 | 5.06125 |
| piles.20.one_reading | 0.33825 | 0.368 |
| piles.20.asked | 10.0495 | 10.111 |
| piles.50.one_reading | 0.057 | 0.0715 |
| piles.50.asked | 25.0305 | 25.17075 |
| piles_held.5.asked | 2.72525 | 2.75575 |
| piles_held.10.asked | 5.41925 | 5.47825 |
| piles_held.20.asked | 10.78825 | 10.89375 |
| piles_held.50.asked | 27.234 | 27.50125 |
| languages.tuned.Hindi.words | 74.19827691551943 | 74.28863657022742 |
| languages.tuned.Hindi.letters | 88.08900888505808 | 88.19748389839569 |
| languages.tuned.Marathi.words | 73.2671061271001 | 73.13779413861656 |
| languages.tuned.Marathi.letters | 88.18261477338798 | 88.08322617460307 |
| languages.tuned.Marathi.runaway | 2 | 1 |
| languages.tuned.English.words | 95.91665941669687 | 95.90736184596263 |
| languages.tuned.English.letters | 98.96214046814532 | 98.93229453176109 |
| languages.tuned.all test.values_right | 81.16032439176544 | 81.01476398419629 |
| languages.tuned.all test.with_digits_right | 84.07921810699588 | 83.97633744855968 |
| languages.tuned.bilingual, latin digits.values_right | 84.39490445859873 | 84.43471337579618 |
| languages.tuned.bilingual, latin digits.with_digits_right | 87.33990147783251 | 87.38916256157636 |
| languages.tuned.copy: clean.values_right | 82.48036826428378 | 82.45329000812347 |
| languages.tuned.hindi, devanagari digits.values_right | 70.90261282660333 | 70.30878859857482 |
| languages.tuned.hindi, devanagari digits.with_digits_right | 73.02052785923753 | 72.58064516129032 |
| languages.tuned.hindi, latin digits.values_right | 81.51202749140893 | 81.30584192439862 |
| languages.tuned.hindi, latin digits.with_digits_right | 84.8639455782313 | 84.6938775510204 |
| languages.tuned.copy: carbon_duplicate.values_right | 74.35456110154905 | 73.8382099827883 |
| languages.tuned.copy: carbon_duplicate.with_digits_right | 77.24288840262582 | 77.02407002188184 |
| languages.tuned.copy: photocopy_generations.values_right | 79.4392523364486 | 78.8785046728972 |
| languages.tuned.copy: photocopy_generations.with_digits_right | 83.2183908045977 | 82.52873563218391 |
| languages.tuned.all clean_source.values_right | 82.8853046594982 | 82.70609318996416 |
| languages.tuned.all clean_source.with_digits_right | 85.42600896860986 | 85.20179372197309 |
