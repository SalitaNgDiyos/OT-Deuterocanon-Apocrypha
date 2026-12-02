# Greek-Orthodox-Bible
Digital version of the Greek Old Testament Bible
<a rel="license" href="http://creativecommons.org/licenses/by-nc-sa/4.0/"><img alt="Creative Commons License" style="border-width:0" src="https://i.creativecommons.org/l/by-nc-sa/4.0/88x31.png" /></a><br /><span xmlns:dct="http://purl.org/dc/terms/" property="dct:title">Greek Apocrypha</span> by <span xmlns:cc="http://creativecommons.org/ns#" property="cc:attributionName">Community Chapel Fellowship</span> is licensed under a <a rel="license" href="http://creativecommons.org/licenses/by-nc-sa/4.0/">Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License</a>.<br />Based on a work at <a xmlns:dct="http://purl.org/dc/terms/" href="http://www.archive.org/details/septuagintversio1900bren" rel="dct:source">http://www.archive.org/details/septuagintversio1900bren</a>.<br />Permissions beyond the scope of this license may be available at <a xmlns:cc="http://creativecommons.org/ns#" href="http://communitychaplainfellowship.org" rel="cc:morePermissions">http://communitychaplainfellowship.org</a>.


## Tagged deuterocanon (USFM), aligned to The Bible Maker verse layouts

Updated 2026-12-02_1221 (Asia/Manila). The Greek deuterocanon and apocrypha books, tagged with Strong's/EPV numbers, morphology and lemmas, one folder per edition:

* USFM/Rahlfs: Rahlfs 1935 (CATSS text), Packard (CATSS) morphology. Verses follow The Bible Maker's Rahlfs layout.
* USFM/Swete: Swete 1909-1930, Robinson morphology. Verses follow The Bible Maker's Swete layout (Sirach prologue in chapter 0, blank verses kept as empty verses).
* USFM/Brenton-Greek: Brenton 1879 Greek, Robinson morphology. Verses follow The Bible Maker's Brenton layout (lettered verses such as Tobit 4:7a and Sirach 1:1a).

Each book was re-split at the verse boundaries of its layout by matching the Greek words; no tagged word was added, removed or changed. ALIGNMENT-REPORT_2026-12-02_1221.md lists verses and tagged words per book and the verses that are empty on purpose (the edition's Greek has no text there). The Prayer of Manasseh and the Prayer of Azariah (S3Y) are kept as they were: the layouts hold them elsewhere (Swete and Rahlfs inside Daniel and the Odes) or not at all.

tools/align_deutero.py is the program that did the re-splitting (AGPL-3.0-or-later). Its reference Greek is eliranwong/LXX-Swete-1930 (Swete) and the CATSS Rahlfs text; for Brenton it goes through the Rahlfs verse and its KJV Apocrypha verse in Sirach 30, 33 and 36 only, and uses Brenton's own verse numbers elsewhere.
