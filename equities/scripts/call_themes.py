"""What managements talk about, counted in their own words only (the questions are left out). Times per 1,000 words of management speech."""
import re

NUM = r"(?:\d[\d,.]*\s?(?:%|percent|per cent|crores?|cr\b|million|billion|x\b|times|bps|basis points))"
THEMES = {
    "ahead": ("Growing faster than the industry", r"out ?-?perform\w*|outgr[eo]w\w*|faster than (?:the )?(?:industry|market)|(?:higher|better|ahead|more) than (?:the )?(?:industry|market)|(?:gain\w*|increas\w*|improv\w*|grow\w*) (?:in |our |of |the |some |good )*market share|market share (?:gain\w*|has (?:gone up|increased|improved))"),
    "orders": ("New orders and new customers", r"new (?:orders?|business(?:es)? w[io]ns?|customers?|clients?|programs?|contracts?)|order ?-?book|order inflows?|order wins?|orders? (?:won|received|secured|booked)|(?:won|bagged|secured|awarded) (?:\w+ ){0,4}(?:orders?|business|contracts?|projects?)"),
    "content": ("A richer product", r"content per|kit value|value per vehicle|premiumi[sz]\w*|premium (?:products?|segments?|range|models?)|value[- ]added|product mix|richer mix|better mix|higher realisations?|higher realizations?"),
    "capex": ("Adding capacity", r"cap(?:acity|ex)\W+(?:\w+\W+){0,4}(?:expan\w+|addition\w*|increas\w+|add\w*|enhanc\w+)|(?:expan\w+|add\w*|increas\w+|enhanc\w+)\W+(?:\w+\W+){0,4}capacity|new plants?|new facilit\w+|green ?field|brown ?field|commission\w+"),
    "tech": ("Building its own technology", r"r ?(?:&|and) ?d\b|research and development|patents?|in-house (?:design|develop\w+|technolog\w+)|technolog\w+ (?:partner\w*|tie-?ups?|cent(?:er|re))|new product\w*|product development"),
    "target": ("A target with a number in it", rf"(?:target|guid|aim|aspir|expect|confident|should (?:be able|reach|do|grow|cross)|we will (?:reach|grow|cross|do)|vision)\w*\W+(?:\w+\W+){{0,14}}?{NUM}"),
    "cash": ("Paying down debt, free cash", r"(?:reduc\w+|repa\w+|bring\w* down|lower\w*)\W+(?:\w+\W+){0,4}(?:debt|borrowings?)|debt[- ](?:free|reduction|repayment)|net cash|free cash ?flows?|deleverag\w+"),
    "margin": ("Margins can rise", r"margins?\W+(?:\w+\W+){0,5}(?:improv\w+|expan\w+|increas\w+|go(?:ing)? up|better|higher)|(?:improv\w+|expan\w+|increas\w+|better|higher)\W+(?:\w+\W+){0,4}margins?|operating leverage"),
    "other": ("Buying or starting other businesses", r"acqui(?:re|red|ring|sition|sitions)\b|inorganic\w*|diversif\w+|joint ventures?|new (?:verticals?|segments?|business lines?)|adjacen\w+"),
    "costs": ("Costs of material, freight, power", r"raw materials?|commodit(?:y|ies)|freight|input costs?|inflation\w*|energy costs?|power costs?|fuel costs?|pass(?:ed|ing)?[- ](?:through|on)|price (?:increase|hike)s?"),
    "blame": ("Blaming things outside", r"head ?winds?|challenging|uncertain\w*|volatil\w+|geo-?political|slow ?down|disruption\w*|shortages?|lockdowns?|war\b|difficult (?:environment|market|quarter|times?)|muted|subdued|tepid|sluggish"),
    "fog": ("Not answering", r"(?:do not|don't|not) have (?:the|that|those|exact|any)?\W*(?:\w+\W+){0,3}(?:number|figure|detail|data|breakup)s?|(?:will|can|shall) (?:get back|revert|come back)|(?:cannot|can't|not able to|unable to|would not|wouldn't|difficult to|hard to|too early to) (?:\w+ ){0,2}(?:share|disclose|comment|say|give|quantify|tell|predict|specify)|not in a position"),
}
RX = {k: re.compile(r"\b(?:" + v[1] + ")", re.I) for k, v in THEMES.items()}
SPEAK = re.compile(r"(?<![\w.])((?:(?:Mr|Ms|Mrs|Dr)\.? )?[A-Z][\w.'’]*(?: [A-Z][\w.'’&]*){0,4}) ?: ")


def management(pages):
    """(opening and answers, words) with the questions and the operator left out."""
    t = re.sub(r"[\ufffe\ufffd\xad]", "", re.sub(r"\s+", " ", " ".join(pages)))
    asked = {w.lower() for m in re.finditer(r"(?:line of|question (?:is |comes? )?from|is from|next from) (?:the line of )?((?:(?:Mr|Ms|Mrs|Dr)\.? )?[A-Z][\w.'’]*(?: [A-Z][\w.'’]*){0,3})", t) for w in re.sub(r"^(?:Mr|Ms|Mrs|Dr)\.? ", "", m[1]).split()[:1]}
    cut = [(m.start(), m.end(), m[1]) for m in SPEAK.finditer(t)]
    out = []
    for n, (a, b, who) in enumerate(cut):
        w = re.sub(r"^(?:Mr|Ms|Mrs|Dr)\.? ", "", who).lower()
        if re.search(r"moderator|operator|participant|analyst|management:|page", w) or w.split()[0] in asked:
            continue
        out.append(t[b:cut[n + 1][0] if n + 1 < len(cut) else len(t)])
    s = " ".join(out)
    return s if len(s.split()) >= .35 * len(t.split()) else t


def count(pages):
    s = management(pages); n = len(s.split())
    return {k: round(1000 * len(r.findall(s)) / n, 3) for k, r in RX.items()} | {"words": n} if n > 1500 else None
