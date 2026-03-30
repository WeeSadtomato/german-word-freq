# German Stop Words
# A comprehensive list of common German function words that carry little lexical meaning.

GERMAN_STOPWORDS = {
    # Articles
    "der", "die", "das", "dem", "den", "des",
    "ein", "eine", "einem", "einen", "einer", "eines",

    # Pronouns
    "ich", "du", "er", "sie", "es", "wir", "ihr",
    "mich", "dich", "sich", "uns", "euch",
    "mir", "dir", "ihm", "ihr", "ihnen",
    "mein", "meine", "meinem", "meinen", "meiner", "meines",
    "dein", "deine", "deinem", "deinen", "deiner", "deines",
    "sein", "seine", "seinem", "seinen", "seiner", "seines",
    "unser", "unsere", "unserem", "unseren", "unserer", "unseres",
    "euer", "eure", "eurem", "euren", "eurer", "eures",
    "ihr", "ihre", "ihrem", "ihren", "ihrer", "ihres",
    "man", "jemand", "niemand", "wer", "was",

    # Demonstrative pronouns
    "dieser", "diese", "diesem", "diesen", "dieses",
    "jener", "jene", "jenem", "jenen", "jenes",
    "derselbe", "dieselbe", "dasselbe",
    "selbst", "selber",

    # Prepositions
    "an", "auf", "aus", "bei", "bis", "durch", "für",
    "gegen", "hinter", "in", "mit", "nach", "neben",
    "ob", "ohne", "seit", "trotz", "über", "um",
    "unter", "von", "vor", "während", "wegen",
    "weil", "zu", "zum", "zur", "beim", "vom",
    "ins", "im", "am", "ans",

    # Conjunctions
    "aber", "als", "also", "auch", "bevor", "bis",
    "da", "damit", "dass", "denn", "doch",
    "entweder", "falls", "jedoch", "nachdem",
    "noch", "nun", "ob", "obwohl", "oder",
    "seit", "seitdem", "sodass", "sobald",
    "sofern", "solange", "sondern", "sonst",
    "soweit", "sowohl", "und", "während",
    "wann", "wenn", "wie", "wiewohl", "wo",
    "wohingegen", "zumal",

    # Auxiliaries & modal verbs
    "bin", "bist", "ist", "sind", "seid",
    "war", "waren", "warst", "wart",
    "sei", "seien", "wäre", "wären",
    "habe", "hast", "hat", "haben", "habt",
    "hatte", "hattest", "hatten", "hattet",
    "hätte", "hätten",
    "werde", "wirst", "wird", "werden", "werdet",
    "wurde", "wurdest", "wurden", "wurdet",
    "worden", "geworden",
    "kann", "kannst", "können", "konnte", "konnten",
    "darf", "darfst", "dürfen", "durfte", "durften",
    "muss", "musst", "müssen", "musste", "mussten",
    "soll", "sollst", "sollen", "sollte", "sollten",
    "will", "willst", "wollen", "wollte", "wollten",
    "mag", "magst", "mögen", "mochte", "mochten",
    "möchte", "möchten",

    # Negation
    "nicht", "kein", "keine", "keinem", "keinen", "keiner", "keines",
    "nein", "nie", "niemals", "nirgends", "nirgendwo",

    # Adverbs
    "ab", "bereits", "bisher", "bitte", "da", "dabei",
    "dadurch", "dafür", "dagegen", "daher", "dahin",
    "damals", "danach", "daneben", "dann", "darum",
    "darauf", "daraus", "darin", "darüber", "darunter",
    "davor", "dazu", "doch", "dort", "eben",
    "eigentlich", "einmal", "endlich", "erst", "ganz",
    "gar", "gern", "gerne", "gestern", "heute",
    "hier", "hin", "hingegen", "hinten", "hoch",
    "immer", "indem", "ja", "jetzt", "lang", "lange",
    "mal", "mehr", "meist", "meistens", "morgen",
    "natürlich", "noch", "nun", "nur", "oben",
    "oft", "plötzlich", "schon", "sehr", "so",
    "sogar", "sonst", "trotzdem", "unten", "vielleicht",
    "vorn", "vorne", "weiter", "wieder", "wirklich",
    "wo", "woher", "wohin", "zuletzt", "zuvor", "zwar",

    # Quantifiers / determiners
    "all", "alle", "allem", "allen", "aller", "alles",
    "ander", "andere", "anderem", "anderen", "anderer", "anderes",
    "beide", "beiden", "beides",
    "einig", "einige", "einigem", "einigen", "einiger", "einiges",
    "etwas", "genug", "jede", "jedem", "jeden", "jeder", "jedes",
    "jede", "manch", "manche", "manchem", "manchen", "mancher", "manches",
    "mehr", "mehrere", "viel", "viele", "vielerlei", "wenig", "wenige",
    "weniger",

    # Common abbreviations expanded
    "usw", "bzw", "evtl", "ggf", "inkl", "bsp", "z",

    # Filler words
    "halt", "nämlich", "überhaupt", "zumindest",
}
