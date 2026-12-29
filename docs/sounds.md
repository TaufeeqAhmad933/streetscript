# Where the sound claims come from

`plan_signs`, the tool in our connector, says for every letter whether its sound matches the reader's own letter: **exact**, **approximate** or **none**. The rules are in [`phonetics.py`](../phonetics.py). No model is asked.

Two letters at the same place in two scripts are spelled alike. That does not prove that they sound alike, so each pair was checked against published descriptions. Only Hindi, Telugu and Kannada have been compared letter by letter. For the other readers nothing is called exact, except for English and a few plain consonants.

| Claim | Source |
|---|---|
| Telugu శ is /ʃ/, ష is /ʂ/, స is /s/, ళ is /ɭ/, ణ is /ɳ/, ట is /ʈ/, త is dental /t̪/. ఐ is /ai/ and ఔ is /au/ | [Telugu language](https://en.wikipedia.org/wiki/Telugu_language), [Telugu script](https://en.wikipedia.org/wiki/Telugu_script) |
| చ and జ are ch and j before i and e, but ts and dz before a, u and o in native words. Borrowed words keep ch and j | [Illustration of the IPA: Telugu](https://www.cambridge.org/core/product/546440D379A9139BFBB590254E50ED6B/core-reader), Journal of the International Phonetic Association |
| The breathy letters came in with borrowed words, and everyday speech uses them less | the same |
| ఫ is /pʰ/, often said f | the same |
| ం in Telugu depends on what follows. It is m at the end of a word, before p and b, and before వ శ ష స హ. It is n, shaped by the next letter, before the other stops | Sree Ganesh, [Typological Features Template for Telugu](https://d-nb.info/1221371320/34), TypeCraft |
| The same m, in a softened form, at the end of a word and before ర ఫ స శ హ ల వ | Peri Bhaskararao and Arpita Ray, [Telugu](https://www.cambridge.org/core/product/546440D379A9139BFBB590254E50ED6B/core-reader), Illustrations of the IPA, Journal of the International Phonetic Association 47(2), 2017, "Allophones of consonants" |
| ಂ in Kannada is m at the end of a word, and otherwise a nasal shaped by the next letter | SIL Global, [Kannada](https://writingsystems.info/scrlang/scripts/knda/) |
| Kannada ಶ is /ʃ/, ಳ is /ɭ/, ಣ is /ɳ/. ಷ is /ʂ/, commonly said /ʃ/ | [Kannada](https://en.wikipedia.org/wiki/Kannada) |
| Hindi has no short e or o. ऐ is [ɛː] and औ is [ɔː]. ष is usually /ʃ/ and ण usually /n/ in everyday speech. ड़ is a flap | [Hindustani phonology](https://en.wikipedia.org/wiki/Hindustani_phonology) |
| Hindi drops the a at the end of a word. Telugu and Kannada keep it | [Schwa deletion](https://en.wikipedia.org/wiki/Schwa_deletion_in_Indo-Aryan_languages) |
| ऋ is ri in Hindi. ळ is a regular letter of Marathi and some others, and is not in the Hindi sound list | [Devanagari](https://en.wikipedia.org/wiki/Devanagari) |
| The library spelling | [ISO 15919](https://en.wikipedia.org/wiki/ISO_15919) |

## Not settled

- **శ in everyday Telugu.** The sound tables give sh. The same Wikipedia page also says that most speech uses s. Its footnote leads to C. P. Brown's Grammar of the Telugu Language, a work of the 19th century. The two do not fit together, so the tool gives sh and claims no change to s. A Telugu reader should confirm it.
- **జ్ఞ in Telugu and ಜ್ಞ in Kannada.** We found no source that we trust, so the tool only says that the pair is not said letter by letter.
- **ఋ and ಋ.** ri or ru. Marked approximate.
- **ం before య in Telugu.** Neither source names it, so the tool calls it unconfirmed.
- **ಂ in Kannada, and ं in Hindi, before letters that are not stops**, as in ಸಂಸ್ಥೆ and संस्था. We found no source, so the tool calls it unconfirmed. The n in the English spelling only marks its place.
- **m is a simplification.** At the end of a Telugu word and before స or హ, the lips often do not close fully.
- **ఐ and ఔ beside Kannada ಐ and ಔ.** The [romanization table](https://en.wikisource.org/wiki/Kannada_romanization_table) spells them alike, which says nothing about sound. The [Kannada script](https://en.wikipedia.org/wiki/Kannada_script) page gives /ai/ and /au/ in two examples, but one of them looks like a slip. Marked approximate until a source compares them.
- **్యా in English words**, as in బ్యాంక్. Usually closer to the a of bank than to yaa. The tool spells it "byaank".
- **The a that Hindi drops inside a word.** The tool says that it happens, but does not say where.

No fluent reader has checked these rules yet.

The sources were read through a tool that sums up a page. Check the wording at the source before quoting it.
