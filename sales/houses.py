"""One table for the names of fund houses: what each is called on every page, and how the exchanges and the files spell it."""
import re

# the one name shown, where the registry's short name is not clear enough on its own. Everywhere else the short name is the name.
SHOWN = {"icici": "ICICI Pru Life", "sbi": "SBI Life", "invesco": "Invesco MF", "absli": "ABSL Life", "bhartiaxa": "Bharti AXA Life", "generali": "Generali Central Life", "jio": "Jio BlackRock MF"}


def one_name(key, house):
    """Both `name` and `short` of a registry row become the one name; `house` stays the full legal name."""
    house["name"] = house["short"] = SHOWN.get(key, house["short"])


# how NSE writes a house -> its key. An insurer and the fund house of the same group are two different clients.
BRANDS = [("icici prudential mutual", "icicimf"), ("icici prudential life", "icici"), ("icici life insurance", "icici"), ("icici prudential pension", "icicipension"), ("sbi mutual", "sbimf"), ("sbi life", "sbi"),
          ("nippon india mutual", "nippon"), ("dsp mutual", "dsp"), ("dsp blackrock mutual", "dsp"), ("ppfas mutual", "ppfas"), ("parag parikh", "ppfas"), ("union mutual", "union"),
          ("groww mutual", "groww"), ("helios mutual", "helios"), ("old bridge mutual", "oldbridge"), ("shriram mutual", "shriram"), ("mirae asset mutual", "mirae"),
          ("hsbc mutual", "hsbc"), ("bajaj finserv mutual", "bajaj"), ("aditya birla sun life mutual", "absl"), ("motilal oswal mutual", "motilal"), ("uti mutual", "uti"),
          ("pgim india mutual", "pgim"), ("baroda bnp paribas mutual", "baroda"), ("iti mutual", "iti"), ("abakkus mutual", "abakkus"), ("capitalmind mutual", "capitalmind"),
          ("samco mutual", "samco"), ("unifi mutual", "unifi"), ("bank of india mutual", "boi"), ("hdfc mutual", "hdfc"), ("axis mutual", "axis"), ("tata mutual", "tata"),
          ("bandhan mutual", "bandhan"), ("franklin templeton mutual", "franklin"), ("franklin india mutual", "franklin"), ("canara robeco mutual", "canara"), ("sundaram mutual", "sundaram"),
          ("quant mutual", "quant"), ("whiteoak capital mutual", "whiteoak"), ("360 one mutual", "360one"), ("lic mutual", "licmf"), ("quantum mutual", "quantum"), ("nj mutual", "nj"),
          ("the wealth company mutual", "wealthco"), ("taurus mutual", "taurus"), ("carnelian mutual", "carnelian"), ("jio blackrock mutual", "jio"), ("jioblackrock mutual", "jio"),
          ("invesco mutual", "invesco"), ("invesco india mutual", "invesco"), ("kotak mahindra mutual", "kotak"), ("edelweiss mutual", "edelweiss"),
          ("mahindra manulife mutual", "mahindra"), ("mahindra mutual", "mahindra"),
          ("max life insurance", "axismaxlife"), ("axis max life", "axismaxlife"), ("bajaj allianz life", "bajajlife"), ("bajaj life insurance", "bajajlife"), ("canara hsbc", "canarahsbc"),
          ("hdfc standard life", "hdfclife"), ("hdfc life insurance", "hdfclife"), ("kotak mahindra life", "kotaklife"), ("kotak life", "kotaklife"), ("aditya birla sun life insurance", "absli"),
          ("birla sun life insurance", "absli"), ("pnb metlife", "pnbmetlife"), ("indiafirst life", "indiafirst"), ("india first life", "indiafirst"), ("aviva life", "avivalife"),
          ("bharti axa life", "bhartiaxa"), ("generali central life", "generali"), ("future generali india life", "generali"), ("bandhan life", "bandhanlife"), ("aegon life", "bandhanlife"),
          ("trust mutual", "trust"), ("jm financial mutual", "jm"), ("navi mutual", "navi"), ("sbi pension", "sbipension"), ("lic pension", "licpension"), ("hdfc pension", "hdfcpension"),
          ("uti pension", "utipension"), ("uti retirement", "utipension"), ("axis pension", "axispension"), ("tata pension", "tatapension"), ("aditya birla sun life pension", "abslpension"), ("dsp pension", "dsppension")]
INSTITUTION = re.compile(r"\bmutual fund\b|\blife insurance\b|general insurance|national pension system|\bnps trust\b|pension fund (manage|ltd|limited)", re.I)
FOREIGN = re.compile(r"factory mutual|american funds", re.I)


def house_of(client):
    """(house key or None, True when it is an Indian fund house, insurer or pension manager)"""
    t = re.sub(r"[^a-z0-9 ]", " ", str(client).lower())
    t = re.sub(r"\s+", " ", t).strip()
    k = next((k for b, k in BRANDS if t.startswith(b)), None)
    return k, bool(k or INSTITUTION.search(t) and not FOREIGN.search(t))
