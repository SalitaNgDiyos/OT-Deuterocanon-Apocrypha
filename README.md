# Greek-Orthodox-Bible
Digital version of the Greek Old Testament Bible
<a rel="license" href="http://creativecommons.org/licenses/by-nc-sa/4.0/"><img alt="Creative Commons License" style="border-width:0" src="https://i.creativecommons.org/l/by-nc-sa/4.0/88x31.png" /></a><br /><span xmlns:dct="http://purl.org/dc/terms/" property="dct:title">Greek Apocrypha</span> by <span xmlns:cc="http://creativecommons.org/ns#" property="cc:attributionName">Community Chapel Fellowship</span> is licensed under a <a rel="license" href="http://creativecommons.org/licenses/by-nc-sa/4.0/">Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License</a>.<br />Based on a work at <a xmlns:dct="http://purl.org/dc/terms/" href="http://www.archive.org/details/septuagintversio1900bren" rel="dct:source">http://www.archive.org/details/septuagintversio1900bren</a>.<br />Permissions beyond the scope of this license may be available at <a xmlns:cc="http://creativecommons.org/ns#" href="http://communitychaplainfellowship.org" rel="cc:morePermissions">http://communitychaplainfellowship.org</a>.


## Tagged deuterocanon (USFM), aligned to The Bible Maker verse layouts

Updated 2026-12-02_1259 (Asia/Manila). The Greek deuterocanon and apocrypha books, tagged with Strong's/EPV numbers, lemmas and morphology, one folder per edition:

* USFM/Orthodox: the Apostoliki Diakonia Greek Old Testament of the Greek Orthodox Church, Packard (CATSS) and Robinson morphology. Verses follow The Bible Maker's Orthodox layout (Sirach prologue in chapter 0, Letter of Jeremiah 1:1a, the Prayer of Azariah as its own book).
* USFM/Rahlfs: Rahlfs 1935 (CATSS text), Packard (CATSS) morphology. Verses follow The Bible Maker's Rahlfs layout.
* USFM/Swete: Swete 1909-1930, Robinson morphology. Verses follow The Bible Maker's Swete layout (Sirach prologue in chapter 0, blank verses kept as empty verses).
* USFM/Brenton-Greek: Brenton 1879 Greek, Robinson morphology. Verses follow The Bible Maker's Brenton layout (lettered verses such as Tobit 4:7a and Sirach 1:1a).

Each book was re-split at the verse boundaries of its layout by matching the Greek words; no tagged word was lost in the re-splitting. ALIGNMENT-REPORT_2026-12-02_1234.md lists verses and tagged words per book and the verses that are empty on purpose (the edition's Greek has no text there). The Prayer of Manasseh and the Prayer of Azariah (S3Y) of the Rahlfs, Swete and Brenton folders are kept as they were: those layouts hold them elsewhere or not at all.

logs/ lists every correction made to words and tags: Orthodox_tagging_changes (the Orthodox text: misprints, fused words, an editorial note removed from 4 Maccabees 1:35, numbers and codes), Rahlfs_Swete_Brenton_corrections (the same number and lemma corrections in the other three), and Orthodox_needs_review (words whose right number GBL-EPV did not have yet). Deuterocanon_number_fixes_2026-12-02_1259 lists the later retagging to GBL-EPV 2026-12-02_1259, which settled those four words: γέρας G15738, ἠχώ G15739, ἐρεθισμός G7652 and σωρός G15740; ἐκπολεμέω moved from G15733 (ἐπιστρώννυμι) to its own G15741, and a few compound words (διευλαβέομαι, προσεῖπον, Ατηρ) now carry the numbers the LXX modules use.

tools/ holds the programs that did the work (AGPL-3.0-or-later): align_deutero.py (verse re-splitting), tag_orthodox.py (Orthodox tagging), fix_sets.py (shared corrections), fix_numbers.py (the 2026-12-02_1259 retagging of these files, the LXX modules and GBL-EPV together) and their helpers. Their reference Greek is eliranwong/LXX-Swete-1930 (Swete) and the CATSS Rahlfs text; the tags are checked against the LXX Rahlfs+, Brenton+ and SweteLXX+ theWord modules and the GBL-EPV dictionary.
