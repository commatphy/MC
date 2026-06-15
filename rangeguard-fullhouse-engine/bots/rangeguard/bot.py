import random
import time

try:
    import eval7
    HAS_EVAL7 = True
except Exception:
    eval7 = None
    HAS_EVAL7 = False

BIG_BLIND = 100
SMALL_BLIND = 50
STARTING_STACK = 10000
TIME_BUDGET = 1.55
RANKS = "23456789TJQKA"
SUITS = "shdc"
RANK_INDEX = {r: i for i, r in enumerate(RANKS)}
RANK_VALUE = {r: i + 2 for i, r in enumerate(RANKS)}
FULL_DECK = [r + s for r in RANKS for s in SUITS]

CFG = {
    "open_hu": 2.12,
    "open_hu_short": 2.05,
    "open_multi": 2.40,
    "threebet_small": 3.10,
    "threebet_normal": 3.30,
    "fourbet": 2.30,
    "value_eq": 0.70,
    "thin_eq": 0.58,
    "raise_eq": 0.86,
    "call_margin_hu": 0.08,
    "call_margin_multi": 0.14,
    "short_stack_bb": 25,
    "preserve_stack_bb": 35,
    "critical_stack_bb": 12,
    "flop_sims": 280,
    "turn_sims": 360,
    "river_sims": 460,
}

EQUITY_CACHE = {}


def clamp(value, low, high):
    return max(low, min(high, value))


def safe_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default


def safe_list(value):
    return list(value) if isinstance(value, list) else []


def safe_dict(value):
    return dict(value) if isinstance(value, dict) else {}


def clean_cards(cards, limit):
    out = []
    seen = set()
    for raw in safe_list(cards):
        if not isinstance(raw, str) or len(raw) < 2:
            continue
        card = raw[0] + raw[1]
        if card[0] not in RANK_INDEX or card[1] not in SUITS or card in seen:
            continue
        seen.add(card)
        out.append(card)
        if len(out) >= limit:
            break
    return out


def rank_span(a, b):
    if a not in RANK_INDEX or b not in RANK_INDEX:
        return []
    lo = min(RANK_INDEX[a], RANK_INDEX[b])
    hi = max(RANK_INDEX[a], RANK_INDEX[b])
    return [RANKS[i] for i in range(lo, hi + 1)]


def expand_range(text, value=1.0):
    result = {}
    if not text:
        return result
    for raw in text.split(","):
        item = raw.strip()
        if not item:
            continue
        try:
            if len(item) == 2 and item[0] == item[1] and item[0] in RANK_INDEX:
                result[item] = value
                continue
            if len(item) == 3 and item[0] == item[1] and item[2] == "+" and item[0] in RANK_INDEX:
                for i in range(RANK_INDEX[item[0]], len(RANKS)):
                    result[RANKS[i] + RANKS[i]] = value
                continue
            if "-" in item:
                left, right = [part.strip() for part in item.split("-", 1)]
                if len(left) == 2 and len(right) == 2 and left[0] == left[1] and right[0] == right[1]:
                    for r in rank_span(left[0], right[0]):
                        result[r + r] = value
                    continue
                if len(left) == 3 and len(right) == 3 and left[0] == right[0] and left[2] == right[2] and left[2] in ("s", "o"):
                    high = left[0]
                    suit = left[2]
                    for low in rank_span(left[1], right[1]):
                        if low != high and RANK_INDEX[low] < RANK_INDEX[high]:
                            result[high + low + suit] = value
                    continue
            if len(item) == 4 and item[3] == "+" and item[0] in RANK_INDEX and item[1] in RANK_INDEX and item[2] in ("s", "o"):
                high, low, suit = item[0], item[1], item[2]
                for i in range(RANK_INDEX[low], RANK_INDEX[high]):
                    result[high + RANKS[i] + suit] = value
                continue
            if len(item) == 3 and item[0] in RANK_INDEX and item[1] in RANK_INDEX and item[2] in ("s", "o") and item[0] != item[1]:
                high, low = (item[0], item[1]) if RANK_INDEX[item[0]] > RANK_INDEX[item[1]] else (item[1], item[0])
                result[high + low + item[2]] = value
        except Exception:
            continue
    return result


def merge_ranges(*ranges):
    merged = {}
    for table in ranges:
        for code, val in table.items():
            if val > merged.get(code, 0.0):
                merged[code] = val
    return merged


EARLY_OPEN = expand_range("77+,A8s+,KTs+,QTs+,JTs,ATo+,KQo")
MIDDLE_OPEN = expand_range("66+,A5s+,K9s+,Q9s+,J9s+,T9s,98s,A9o+,KTo+,QJo")
LATE_OPEN = merge_ranges(
    expand_range("44+,A2s+,K7s+,Q8s+,J8s+,T8s+,97s+,87s,76s,A8o+,KTo+,QTo+,JTo"),
    expand_range("K5s,Q6s,J7s,T7s,65s", 0.45),
)
BTN_OPEN = merge_ranges(
    expand_range("22+,A2s+,K2s+,Q5s+,J7s+,T7s+,97s+,87s,76s,65s,A5o+,K8o+,Q9o+,J9o+,T9o"),
    expand_range("Q3s,Q4s,J5s,J6s,T6s,86s,75s,64s,54s,K5o-K7o,Q8o,J8o,T8o", 0.42),
)
SB_OPEN = expand_range("33+,A2s+,K5s+,Q8s+,J8s+,T8s+,98s,87s,76s,A7o+,K9o+,QTo+,JTo")
RFI_BY_POS = {"LJ": EARLY_OPEN, "HJ": MIDDLE_OPEN, "CO": LATE_OPEN, "BTN": BTN_OPEN, "SB": SB_OPEN}

HU_BTN_OPEN = BTN_OPEN
HU_BB_3BET_VALUE = expand_range("TT+,AJs+,AQo+,KQs")
HU_BB_3BET_MIX = expand_range("99,88,77,ATs,A5s,A4s,KQo,KJs,QJs,JTs", 0.16)
HU_BB_CALL = expand_range("22-99,A2s-A9s,K2s-KTs,Q5s-QTs,J7s-JTs,T7s-T9s,97s,87s,76s,65s,A2o-A9o,K8o-KJo,Q9o-QJo,J9o-JTo,T9o")

THREEBET_BY_POS = {
    ("BB", "BTN"): merge_ranges(HU_BB_3BET_VALUE, HU_BB_3BET_MIX),
    ("SB", "BTN"): expand_range("99+,AJs+,AQo+,KQs,A5s,A4s"),
    ("BTN", "CO"): expand_range("TT+,AJs+,AQo+,KQs,A5s,A4s"),
    ("CO", "HJ"): expand_range("TT+,AQs+,AQo+,KQs,A5s"),
    ("HJ", "LJ"): expand_range("JJ+,AQs+,AKo"),
}
CALL_BY_POS = {
    ("BB", "BTN"): HU_BB_CALL,
    ("BB", "CO"): expand_range("22-99,A2s-ATs,K7s-KQs,Q8s+,J8s+,T8s+,98s,87s,76s,A8o+,KTo+,QTo+,JTo"),
    ("BTN", "CO"): expand_range("22-JJ,AJs-ATs,KQs-KTs,QJs,JTs,T9s,98s,87s"),
    ("CO", "HJ"): expand_range("66-JJ,AQs-ATs,KQs,QJs,JTs,T9s"),
}

FOURBET_VALUE = expand_range("QQ+,AKs,AKo")
FIVEBET_VALUE = expand_range("KK+,AKs")
SHORT_BTN_SHOVE_12 = expand_range("22+,A2s+,A8o+,K9s+,KTo+,QTs+,QJo,JTs")
SHORT_BTN_SHOVE_18 = expand_range("77+,AJs+,AQo+,KQs")
SHORT_BB_REJAM = expand_range("66+,ATs+,AJo+,KQs")
MEDIUM_BB_REJAM = expand_range("77+,AJs+,AQo+,KQs")
PURE_MONSTERS = {"AA", "KK"}
TIGHT_MONSTERS = {"AA", "KK", "QQ", "AKs", "AKo"}
BOTTOM_SHORT_REJAM = {"66", "ATs", "AJo"}


def range_freq(table, hand):
    return float(table.get(hand, 0.0))


def hand_code(cards):
    if len(cards) != 2:
        return ""
    r1, s1 = cards[0][0], cards[0][1]
    r2, s2 = cards[1][0], cards[1][1]
    if r1 == r2:
        return r1 + r2
    if RANK_INDEX[r1] < RANK_INDEX[r2]:
        r1, r2, s1, s2 = r2, r1, s2, s1
    return r1 + r2 + ("s" if s1 == s2 else "o")


def action_name(item):
    return str(safe_dict(item).get("action", "")).lower()


def action_amount(item):
    return max(0, safe_int(safe_dict(item).get("amount", 0), 0))


def action_seat(item):
    try:
        return int(safe_dict(item).get("seat"))
    except Exception:
        return None


def blind_seats(action_log):
    small = None
    big = None
    for item in action_log:
        name = action_name(item)
        if name == "small_blind":
            small = action_seat(item)
        elif name == "big_blind":
            big = action_seat(item)
    return small, big


def player_live(player):
    p = safe_dict(player)
    if p.get("is_folded") is True:
        return False
    if str(p.get("state", "")).lower() in ("folded", "busted", "out"):
        return False
    return True


def infer_hero_seat(players, your_stack, bet_this_street):
    exact = []
    stack_match = []
    bet_match = []
    for raw in players:
        p = safe_dict(raw)
        seat = action_seat(p)
        if seat is None:
            continue
        stack = safe_int(p.get("stack", -1), -1)
        street_bet = safe_int(p.get("bet_this_street", -1), -1)
        if player_live(p) and stack == your_stack:
            stack_match.append(seat)
            if street_bet == bet_this_street:
                exact.append(seat)
        if player_live(p) and street_bet == bet_this_street:
            bet_match.append(seat)
    if len(exact) == 1:
        return exact[0]
    if len(stack_match) == 1:
        return stack_match[0]
    if len(bet_match) == 1:
        return bet_match[0]
    return None


def infer_position(state):
    n = state["table_size"]
    hero = state["hero_seat"]
    small, big = blind_seats(state["action_log"])
    if hero is None:
        if n == 2:
            if state["street"] == "preflop":
                if state["amount_owed"] > 0 and state["current_bet"] > BIG_BLIND:
                    return "BB"
                if state["amount_owed"] > 0 and state["current_bet"] <= BIG_BLIND:
                    return "BTN"
                return "BB"
            return "BB"
        return "MP"
    if n == 2:
        if small is not None and hero == small:
            return "BTN"
        if big is not None and hero == big:
            return "BB"
        if state["street"] == "preflop" and state["amount_owed"] > 0:
            return "BB" if state["current_bet"] > BIG_BLIND else "BTN"
        return "BB" if state["can_check"] or state["amount_owed"] <= 0 else "BTN"
    if big is None:
        return "MP"
    button = (big - 2) % n
    offset = (hero - button) % n
    if n >= 6:
        return {0: "BTN", 1: "SB", 2: "BB", 3: "LJ", 4: "HJ", 5: "CO"}.get(offset, "LJ")
    if n == 5:
        return {0: "BTN", 1: "SB", 2: "BB", 3: "HJ", 4: "CO"}.get(offset, "HJ")
    if n == 4:
        return {0: "BTN", 1: "SB", 2: "BB", 3: "CO"}.get(offset, "CO")
    if n == 3:
        return {0: "BTN", 1: "SB", 2: "BB"}.get(offset, "BTN")
    return "MP"


def opponent_position(state, seat):
    small, big = blind_seats(state["action_log"])
    n = state["table_size"]
    if seat is None or big is None:
        return "LJ"
    if n == 2:
        return "BTN" if seat == small else "BB"
    button = (big - 2) % n
    offset = (seat - button) % n
    if n >= 6:
        return {0: "BTN", 1: "SB", 2: "BB", 3: "LJ", 4: "HJ", 5: "CO"}.get(offset, "LJ")
    if n == 5:
        return {0: "BTN", 1: "SB", 2: "BB", 3: "HJ", 4: "CO"}.get(offset, "HJ")
    if n == 4:
        return {0: "BTN", 1: "SB", 2: "BB", 3: "CO"}.get(offset, "CO")
    return "BTN"


def active_opponents(state):
    hero = state["hero_seat"]
    live = 0
    for raw in state["players"]:
        seat = action_seat(raw)
        if hero is not None and seat == hero:
            continue
        if player_live(raw):
            live += 1
    return max(1, live)


def build_state(game_state):
    source = safe_dict(game_state)
    your_cards = clean_cards(source.get("your_cards", []), 2)
    board = clean_cards(source.get("community_cards", []), 5)
    street = str(source.get("street", "preflop")).lower()
    if street not in ("preflop", "flop", "turn", "river"):
        street = "preflop"
    pot = max(0, safe_int(source.get("pot", 0), 0))
    stack = max(0, safe_int(source.get("your_stack", 0), 0))
    owed = max(0, safe_int(source.get("amount_owed", 0), 0))
    current_bet = max(0, safe_int(source.get("current_bet", 0), 0))
    min_raise = max(0, safe_int(source.get("min_raise_to", max(200, current_bet * 2)), max(200, current_bet * 2)))
    can_check = bool(source.get("can_check", owed == 0))
    if owed <= 0:
        can_check = True
    players = [dict(p) for p in safe_list(source.get("players", [])) if isinstance(p, dict)]
    action_log = [dict(e) for e in safe_list(source.get("action_log", [])) if isinstance(e, dict)]
    bet_this_street = max(0, current_bet - owed)
    state = {
        "your_cards": your_cards,
        "community_cards": board,
        "street": street,
        "pot": pot,
        "your_stack": stack,
        "amount_owed": owed,
        "can_check": can_check,
        "current_bet": current_bet,
        "min_raise_to": min_raise,
        "players": players,
        "action_log": action_log,
        "bet_this_street": bet_this_street,
        "max_raise_to": stack + bet_this_street,
        "stack_bb": stack / BIG_BLIND,
        "table_size": max(2, len(players)),
        "hero_seat": infer_hero_seat(players, stack, bet_this_street),
    }
    state["position"] = infer_position(state)
    state["active_opponents"] = active_opponents(state)
    return state


normalize_state = build_state


def stable_seed(state, salt):
    text = "|".join([
        "".join(state["your_cards"]),
        "".join(state["community_cards"]),
        state["street"],
        str(state["pot"]),
        str(state["current_bet"]),
        str(state["amount_owed"]),
        str(state["your_stack"]),
        str(state["table_size"]),
        state["position"],
        str(len(state["action_log"])),
        str(salt),
    ])
    value = 2166136261
    for ch in text:
        value ^= ord(ch)
        value = (value * 16777619) & 0xFFFFFFFF
    return value


def mix(state, salt, probability):
    if probability <= 0:
        return False
    if probability >= 1:
        return True
    return (stable_seed(state, salt) % 10000) < int(probability * 10000)


def fallback_action(state):
    return {"action": "check"} if state["can_check"] else {"action": "fold"}


def stack_risked_pct(state, owed):
    stack = max(1, state["your_stack"])
    invested = max(0, state["bet_this_street"])
    owed = max(0, min(owed, stack))
    return clamp((invested + owed) / max(1, stack + invested), 0.0, 1.0)


def safe_raise_amount(state, target):
    minimum = int(state["min_raise_to"])
    maximum = int(state["max_raise_to"])
    if maximum < minimum:
        return 0
    return int(clamp(int(target), minimum, maximum))


def sanitize_action(action, state):
    fallback = fallback_action(state)
    if not isinstance(action, dict):
        return fallback
    name = str(action.get("action", "")).lower()
    owed = state["amount_owed"]
    if name == "fold":
        return {"action": "check"} if state["can_check"] else {"action": "fold"}
    if name == "check":
        return {"action": "check"} if state["can_check"] else {"action": "fold"}
    if name == "call":
        return {"action": "check"} if owed <= 0 else {"action": "call"}
    if name == "raise":
        amount = safe_raise_amount(state, safe_int(action.get("amount", 0), 0))
        if amount <= 0:
            if state["can_check"] or owed <= 0:
                return {"action": "check"}
            if stack_risked_pct(state, owed) > 0.15:
                return {"action": "fold"}
            return {"action": "call"}
        return {"action": "raise", "amount": amount}
    if name == "all_in":
        hand = hand_code(state["your_cards"])
        stack_bb = state["stack_bb"]
        if state["your_stack"] <= 0:
            return fallback
        if state["street"] == "preflop":
            if stack_bb > 35:
                allowed = hand in PURE_MONSTERS
            elif stack_bb > 25:
                allowed = hand in TIGHT_MONSTERS
            elif stack_bb > 18:
                allowed = hand in TIGHT_MONSTERS or range_freq(MEDIUM_BB_REJAM, hand) > 0
            elif stack_bb > 12:
                allowed = (
                    hand in TIGHT_MONSTERS
                    or range_freq(SHORT_BTN_SHOVE_18, hand) > 0
                    or range_freq(SHORT_BB_REJAM, hand) > 0
                )
            else:
                allowed = (
                    hand in TIGHT_MONSTERS
                    or range_freq(SHORT_BTN_SHOVE_12, hand) > 0
                    or range_freq(SHORT_BB_REJAM, hand) > 0
                )
            return {"action": "all_in"} if allowed else fallback
        risk = stack_risked_pct(state, owed)
        if risk <= 0.18 or (owed <= 0 and state["can_check"]):
            return {"action": "all_in"}
        if state["can_check"] or owed <= 0:
            return {"action": "check"}
        if risk <= 0.18:
            return {"action": "call"}
        return {"action": "fold"}
    return fallback


def preflop_log(state):
    if state["street"] == "preflop":
        return list(state["action_log"])
    output = []
    bets = {}
    for item in state["action_log"]:
        name = action_name(item)
        seat = action_seat(item)
        amount = action_amount(item)
        if name in ("small_blind", "big_blind"):
            output.append(item)
            if seat is not None:
                bets[seat] = amount
            continue
        if name not in ("fold", "check", "call", "raise", "all_in"):
            continue
        output.append(item)
        if seat is not None:
            if name in ("raise", "all_in"):
                bets[seat] = amount
            elif name == "call" and bets:
                bets[seat] = max(bets.values())
            elif name == "check":
                bets[seat] = bets.get(seat, 0)
        if name in ("call", "check") and len(bets) >= 2:
            values = list(bets.values())
            if values and max(values) >= BIG_BLIND and all(v == values[0] for v in values):
                break
    return output


def count_opponent_raises(state):
    hero = state["hero_seat"]
    return sum(1 for e in preflop_log(state) if action_name(e) in ("raise", "all_in") and (hero is None or action_seat(e) != hero))


def count_hero_raises(state):
    hero = state["hero_seat"]
    if hero is None:
        return 0
    return sum(1 for e in preflop_log(state) if action_name(e) in ("raise", "all_in") and action_seat(e) == hero)


def last_aggressor_seat(state):
    hero = state["hero_seat"]
    for e in reversed(state["action_log"]):
        if action_name(e) in ("raise", "all_in") and (hero is None or action_seat(e) != hero):
            return action_seat(e)
    return None


def preflop_scenario(state):
    opp = count_opponent_raises(state)
    hero = count_hero_raises(state)
    if opp == 0:
        return "open"
    if opp == 1 and hero == 0:
        return "face_open"
    if opp == 1 and hero == 1:
        return "face_3bet_as_raiser"
    if opp == 2 and hero == 0:
        return "face_3bet_cold"
    if opp == 2 and hero == 1:
        return "face_4bet_as_raiser"
    return "face_5bet"


def current_line_log(state):
    log = state["action_log"]
    if state["street"] == "preflop":
        return log
    marked = []
    saw_street = False
    for item in log:
        entry = safe_dict(item)
        if "street" in entry:
            saw_street = True
            if str(entry.get("street", "")).lower() == state["street"]:
                name = action_name(entry)
                if name not in ("small_blind", "big_blind"):
                    marked.append(entry)
    if saw_street and marked:
        return marked
    if state["amount_owed"] <= 0:
        return []
    recent = []
    seen_aggression = False
    seen_check = False
    for item in reversed(log):
        name = action_name(item)
        if name in ("small_blind", "big_blind"):
            break
        if name not in ("fold", "check", "call", "raise", "all_in"):
            continue
        if seen_aggression and not seen_check and name in ("call", "fold"):
            break
        recent.append(item)
        if name == "check":
            seen_check = True
        if name in ("raise", "all_in"):
            seen_aggression = True
        if len(recent) >= 6:
            break
    recent.reverse()
    return recent


def current_hand_line(state):
    hero = state["hero_seat"]
    raises = 0
    seen_check = False
    check_raise = False
    for item in current_line_log(state):
        name = action_name(item)
        seat = action_seat(item)
        is_opp = hero is None or seat != hero
        if is_opp and name == "check":
            seen_check = True
        if is_opp and name in ("raise", "all_in"):
            raises += 1
            if seen_check:
                check_raise = True
            if name == "all_in":
                return "allin"
    if state["amount_owed"] > max(1, state["pot"]):
        return "overbet"
    if check_raise:
        return "check_raise"
    if raises >= 3:
        return "triple_barrel"
    if raises >= 2:
        return "double_barrel"
    if raises >= 1:
        return "single_bet"
    return "passive"


def current_hand_call_count(state):
    hero = state["hero_seat"]
    count = 0
    for item in state["action_log"]:
        if action_name(item) != "call":
            continue
        seat = action_seat(item)
        if hero is None or seat != hero:
            count += 1
    return count


def board_features(board):
    if not board:
        return {"paired": 0.0, "monotone": 0.0, "connected": 0.0, "high": 0.0}
    ranks = [c[0] for c in board]
    suits = [c[1] for c in board]
    paired = 1.0 if max(ranks.count(r) for r in set(ranks)) >= 2 else 0.0
    monotone = (max(suits.count(s) for s in set(suits)) - 1) / max(1, len(board) - 1)
    idxs = sorted(RANK_INDEX[r] for r in ranks)
    connected = 0.0
    if len(idxs) >= 2:
        gaps = [idxs[i + 1] - idxs[i] for i in range(len(idxs) - 1)]
        connected = max(0.0, 1.0 - sum(gaps) / max(1, len(gaps) * 4))
    high = max(idxs) / 12.0 if idxs else 0.0
    return {"paired": paired, "monotone": monotone, "connected": connected, "high": high}


def board_danger(board):
    f = board_features(board)
    return clamp((f["paired"] + f["monotone"] + f["connected"] + f["high"]) / 4.0, 0.0, 1.0)


def board_texture(board):
    if len(board) < 3:
        return "dry"
    f = board_features(board)
    if f["monotone"] >= 1.0 or (f["monotone"] >= 0.5 and f["connected"] > 0.45):
        return "wet"
    if f["connected"] > 0.60 and f["paired"] == 0:
        return "wet"
    if f["paired"] or f["connected"] < 0.25:
        return "dry"
    return "medium"


def straight_present(values):
    ranks = set(values)
    if 14 in ranks:
        ranks.add(1)
    ordered = sorted(ranks)
    run = 1
    best = 1
    for i in range(1, len(ordered)):
        if ordered[i] == ordered[i - 1] + 1:
            run += 1
            best = max(best, run)
        elif ordered[i] != ordered[i - 1]:
            run = 1
    return best >= 5


def made_strength(hole, board):
    cards = hole + board
    if len(cards) < 5:
        return "high"
    ranks = [RANK_VALUE[c[0]] for c in cards]
    suits = [c[1] for c in cards]
    counts = sorted((ranks.count(r) for r in set(ranks)), reverse=True)
    first = counts[0] if counts else 1
    second = counts[1] if len(counts) > 1 else 1
    flush = any(suits.count(s) >= 5 for s in set(suits))
    straight = straight_present(ranks)
    if first >= 4:
        return "quads"
    if first >= 3 and second >= 2:
        return "full"
    if flush:
        return "flush"
    if straight:
        return "straight"
    if first >= 3:
        return "trips"
    if first >= 2 and second >= 2:
        return "two_pair"
    if first >= 2:
        return "pair"
    return "high"


def hero_made_class(hole, board):
    overall = made_strength(hole, board)
    if len(hole) < 2 or len(board) < 3:
        return "high"
    hole_ranks = [RANK_VALUE[c[0]] for c in hole]
    board_ranks = [RANK_VALUE[c[0]] for c in board]
    board_counts = {}
    hole_counts = {}
    for r in board_ranks:
        board_counts[r] = board_counts.get(r, 0) + 1
    for r in hole_ranks:
        hole_counts[r] = hole_counts.get(r, 0) + 1
    top_board = max(board_ranks)
    board_pair = any(c >= 2 for c in board_counts.values())
    hero_pairs = {r for r, c in hole_counts.items() if c + board_counts.get(r, 0) >= 2}
    if overall in ("straight", "flush", "full", "quads"):
        return overall
    if overall == "trips":
        for r in set(hole_ranks + board_ranks):
            if hole_counts.get(r, 0) > 0 and hole_counts.get(r, 0) + board_counts.get(r, 0) >= 3:
                return "trips"
        return "board_pair"
    if overall == "two_pair":
        return "two_pair" if hero_pairs else ("board_pair" if board_pair else "high")
    if overall == "pair":
        if not hero_pairs:
            return "board_pair" if board_pair else "high"
        if hole_ranks[0] == hole_ranks[1]:
            return "over_pair" if hole_ranks[0] > top_board else "pair"
        return "top_pair" if max(hero_pairs) == top_board else "pair"
    return "board_pair" if board_pair else "high"


def draw_potential(hole, board):
    if len(board) < 3:
        return 0.0
    cards = hole + board
    suits = [c[1] for c in cards]
    ranks = sorted(set(RANK_VALUE[c[0]] for c in cards))
    if 14 in ranks:
        ranks = [1] + ranks
    flush_draw = any(suits.count(s) == 4 for s in set(suits))
    straight_draw = False
    for i in range(len(ranks)):
        window = ranks[i:i + 4]
        if len(window) == 4 and window[-1] - window[0] <= 4:
            straight_draw = True
            break
    value = 0.0
    if flush_draw:
        value += 0.13
    if straight_draw:
        value += 0.10
    return value


def strong_draw(hole, board):
    return draw_potential(hole, board) >= 0.13


def line_pressure(state, danger, made):
    if state["amount_owed"] <= 0:
        return 0.0
    street = state["street"]
    line = current_hand_line(state)
    bet_frac = state["amount_owed"] / max(1, state["pot"])
    risk = stack_risked_pct(state, state["amount_owed"])
    penalty = 0.02 if street == "flop" else 0.04 if street == "turn" else 0.06
    if line == "double_barrel":
        penalty += 0.04
    elif line == "triple_barrel":
        penalty += 0.08
    elif line == "check_raise":
        penalty += 0.07
    elif line == "overbet":
        penalty += 0.08
    elif line == "allin":
        penalty += 0.12
    if bet_frac >= 0.75:
        penalty += 0.05
    if bet_frac >= 1.0:
        penalty += 0.08
    if risk > 0.25:
        penalty += 0.04
    if risk > 0.40:
        penalty += 0.08
    if danger > 0.55:
        penalty += 0.03
    if street == "river":
        penalty += 0.03
    if made in ("straight", "flush", "full", "quads"):
        penalty *= 0.45
    elif made in ("trips", "two_pair"):
        penalty *= 0.65
    elif made in ("top_pair", "over_pair"):
        penalty *= 0.90
    return clamp(penalty, 0.0, 0.25)


def small_open_factor(open_ratio):
    if open_ratio <= 2.05:
        return 1.35
    if open_ratio <= 2.35:
        return 1.35 - (open_ratio - 2.05) * (0.25 / 0.30)
    if open_ratio <= 2.75:
        return 1.10 - (open_ratio - 2.35) * (0.30 / 0.40)
    return 0.65


def preflop_equity_hint(hole):
    if len(hole) < 2:
        return 0.20
    a = RANK_INDEX.get(hole[0][0], 0)
    b = RANK_INDEX.get(hole[1][0], 0)
    high = max(a, b)
    low = min(a, b)
    if hole[0][0] == hole[1][0]:
        return clamp(0.48 + high * 0.028, 0.20, 0.86)
    eq = 0.28 + high * 0.014 + low * 0.006
    if hole[0][1] == hole[1][1]:
        eq += 0.035
    if abs(a - b) <= 4:
        eq += 0.025
    return clamp(eq, 0.05, 0.82)


def hand_class_to_combos(code, used):
    combos = []
    if len(code) == 2:
        r = code[0]
        for i, s1 in enumerate(SUITS):
            for s2 in SUITS[i + 1:]:
                c1, c2 = r + s1, r + s2
                if c1 not in used and c2 not in used:
                    combos.append((c1, c2))
    elif len(code) == 3:
        r1, r2, suited = code[0], code[1], code[2]
        for s1 in SUITS:
            for s2 in SUITS:
                if suited == "s" and s1 != s2:
                    continue
                if suited == "o" and s1 == s2:
                    continue
                c1, c2 = r1 + s1, r2 + s2
                if c1 not in used and c2 not in used:
                    combos.append((c1, c2))
    return combos


def equity_vs_random(hole, board, opponents=1, sims=300, rng=None, deadline=None):
    if not HAS_EVAL7:
        return preflop_equity_hint(hole)
    key = (tuple(hole), tuple(board), int(opponents), int(sims))
    if key in EQUITY_CACHE:
        return EQUITY_CACHE[key]
    try:
        hero = [eval7.Card(c) for c in hole]
        table = [eval7.Card(c) for c in board]
        used = set(hole + board)
        deck = [eval7.Card(c) for c in FULL_DECK if c not in used]
        need = 5 - len(table)
        rng = rng or random
        wins = 0.0
        done = 0
        sims = max(80, min(520, int(sims)))
        for i in range(sims):
            if deadline is not None and i % 20 == 0 and time.time() > deadline:
                break
            sample = rng.sample(deck, 2 * opponents + need)
            cursor = 0
            villains = []
            for _ in range(opponents):
                villains.append(sample[cursor:cursor + 2])
                cursor += 2
            runout = table + sample[cursor:]
            hero_score = eval7.evaluate(hero + runout)
            best = hero_score
            ties = 1
            for villain in villains:
                score = eval7.evaluate(villain + runout)
                if score > best:
                    best = score
                    ties = 1
                elif score == best:
                    ties += 1
            if hero_score == best:
                wins += 1.0 / ties
            done += 1
        equity = wins / max(1, done)
    except Exception:
        equity = preflop_equity_hint(hole)
    equity = clamp(equity, 0.0, 1.0)
    if len(EQUITY_CACHE) > 500:
        EQUITY_CACHE.clear()
    EQUITY_CACHE[key] = equity
    return equity


def equity_vs_range(hole, board, villain_range, sims=180, rng=None, deadline=None):
    if not HAS_EVAL7 or not villain_range:
        return None
    try:
        used = set(hole + board)
        weighted = []
        weights = []
        for code, value in villain_range.items():
            if value <= 0:
                continue
            for combo in hand_class_to_combos(code, used):
                weighted.append(combo)
                weights.append(value)
        if not weighted:
            return None
        hero = [eval7.Card(c) for c in hole]
        table = [eval7.Card(c) for c in board]
        need = 5 - len(table)
        rng = rng or random
        wins = 0.0
        done = 0
        sims = max(80, min(240, int(sims)))
        for i in range(sims):
            if deadline is not None and i % 16 == 0 and time.time() > deadline:
                break
            combo = rng.choices(weighted, weights=weights, k=1)[0]
            blocked = used | set(combo)
            deck = [c for c in FULL_DECK if c not in blocked]
            extra = rng.sample(deck, need) if need else []
            runout = table + [eval7.Card(c) for c in extra]
            villain = [eval7.Card(combo[0]), eval7.Card(combo[1])]
            hero_score = eval7.evaluate(hero + runout)
            villain_score = eval7.evaluate(villain + runout)
            if hero_score > villain_score:
                wins += 1.0
            elif hero_score == villain_score:
                wins += 0.5
            done += 1
        return clamp(wins / max(1, done), 0.0, 1.0)
    except Exception:
        return None


def aggressor_likely_range(state, seat):
    if seat is None or state["hero_seat"] is None:
        return None
    pos = opponent_position(state, seat)
    raises = count_opponent_raises(state)
    if state["table_size"] == 2:
        base = HU_BTN_OPEN if pos == "BTN" else merge_ranges(HU_BB_3BET_VALUE, HU_BB_3BET_MIX)
    elif raises >= 2:
        base = expand_range("QQ+,AKs,AKo,A5s")
    else:
        base = RFI_BY_POS.get(pos, EARLY_OPEN)
    line = current_hand_line(state)
    if line in ("passive", "single_bet"):
        return base
    if line == "double_barrel":
        keep = {"AA", "KK", "QQ", "JJ", "TT", "AKs", "AKo", "AQs", "AQo", "AJs", "KQs", "KQo", "QJs", "JTs"}
    elif line == "check_raise":
        keep = {"AA", "KK", "QQ", "JJ", "TT", "AKs", "AKo", "AQs", "KQs", "QJs", "JTs", "A5s"}
    else:
        keep = {"AA", "KK", "QQ", "AKs", "AKo", "AQs", "KQs"}
    narrowed = {k: v for k, v in base.items() if k in keep}
    return narrowed or base


def adjusted_frequency(state, base_freq, kind, open_ratio=None):
    f = base_freq
    if kind == "bb_call" and open_ratio is not None:
        f *= small_open_factor(open_ratio)
    if kind in ("value_3bet", "mixed_3bet") and open_ratio is not None:
        f *= small_open_factor(open_ratio)
    if kind == "mixed_3bet":
        if state["stack_bb"] <= 25:
            f = 0.0
        elif state["stack_bb"] <= 35:
            f *= 0.50
        if state["position"] == "BB":
            f *= 0.75
    if kind == "bb_call" and state["stack_bb"] <= 25:
        f *= 0.70
    if state["table_size"] >= 5 and kind in ("call", "bb_call", "mixed_3bet"):
        f *= 0.85
    return clamp(f, 0.0, 1.0)


def preflop_call_cap(state):
    if state["stack_bb"] > 35:
        return 0.16
    if state["stack_bb"] > 25:
        return 0.12
    return 0.10


def decide_preflop_hu(state, code):
    owed = state["amount_owed"]
    stack_bb = state["stack_bb"]
    raises = count_opponent_raises(state)
    pos = state["position"]
    current_bet = state["current_bet"]
    open_ratio = current_bet / BIG_BLIND

    if stack_bb <= 12:
        if raises == 0 and pos == "BTN":
            if range_freq(SHORT_BTN_SHOVE_12, code) > 0:
                return {"action": "all_in"}
            if range_freq(HU_BTN_OPEN, code) > 0 or preflop_equity_hint(state["your_cards"]) >= 0.48:
                return {"action": "raise", "amount": safe_raise_amount(state, BIG_BLIND * 2)}
            return fallback_action(state)
        if raises == 1 and pos == "BB":
            if open_ratio <= 2.5 and range_freq(SHORT_BB_REJAM, code) > 0:
                bottom = 0.30 if code in BOTTOM_SHORT_REJAM else 0.65
                if mix(state, "critical_rejam", bottom):
                    return {"action": "all_in"}
            return {"action": "call"} if code in TIGHT_MONSTERS and stack_risked_pct(state, owed) <= 0.25 else {"action": "fold"}

    if raises == 0:
        if pos == "BTN":
            if 12 < stack_bb <= 18 and range_freq(SHORT_BTN_SHOVE_18, code) > 0 and mix(state, "btn_short_shove", 0.32):
                return {"action": "all_in"}
            freq_open = range_freq(HU_BTN_OPEN, code)
            if preflop_equity_hint(state["your_cards"]) >= 0.50:
                freq_open = max(freq_open, 0.80)
            if mix(state, "hu_btn_open", freq_open):
                size = 2.05 if stack_bb <= 25 else 2.12
                return {"action": "raise", "amount": safe_raise_amount(state, BIG_BLIND * size)}
            return fallback_action(state)
        return {"action": "check"} if state["can_check"] else {"action": "fold"}

    if raises == 1 and pos == "BB":
        if 18 < stack_bb <= 25 and open_ratio <= 2.5 and range_freq(MEDIUM_BB_REJAM, code) > 0 and mix(state, "medium_rejam", 0.55):
            return {"action": "all_in"}
        if 12 < stack_bb <= 18 and open_ratio <= 2.5 and range_freq(SHORT_BB_REJAM, code) > 0:
            bottom = 0.30 if code in BOTTOM_SHORT_REJAM else 0.65
            if mix(state, "short_rejam", bottom):
                return {"action": "all_in"}
        value_freq = adjusted_frequency(state, range_freq(HU_BB_3BET_VALUE, code), "value_3bet", open_ratio)
        if stack_bb > 18 and mix(state, "hu_value_3bet", value_freq):
            mult = 3.10 if open_ratio <= 2.35 else 3.30
            return {"action": "raise", "amount": safe_raise_amount(state, current_bet * mult)}
        mixed_freq = adjusted_frequency(state, range_freq(HU_BB_3BET_MIX, code), "mixed_3bet", open_ratio)
        if stack_bb > 25 and mix(state, "hu_mixed_3bet", mixed_freq):
            mult = 3.05 if open_ratio <= 2.35 else 3.20
            return {"action": "raise", "amount": safe_raise_amount(state, current_bet * mult)}
        call_freq = adjusted_frequency(state, range_freq(HU_BB_CALL, code), "bb_call", open_ratio)
        price = owed / max(1, state["pot"] + owed)
        risk = stack_risked_pct(state, owed)
        cap = preflop_call_cap(state)
        if call_freq > 0 and price <= 0.36 and risk <= cap and mix(state, "hu_bb_call", call_freq):
            return {"action": "call"}
        if open_ratio <= 2.35 and risk <= cap and preflop_equity_hint(state["your_cards"]) >= price / max(1.0, small_open_factor(open_ratio)) + 0.03:
            return {"action": "call"}
        return {"action": "fold"}

    if raises == 2:
        if range_freq(FOURBET_VALUE, code) > 0:
            amount = safe_raise_amount(state, current_bet * 2.25)
            if amount:
                return {"action": "raise", "amount": amount}
        if code in {"QQ", "JJ", "AKo", "AQs"} and stack_risked_pct(state, owed) <= 0.18:
            return {"action": "call"}
        return {"action": "fold"}

    if range_freq(FIVEBET_VALUE, code) > 0 or code in PURE_MONSTERS:
        return {"action": "all_in"}
    return {"action": "fold"}


def decide_preflop(state, code):
    if state["table_size"] == 2:
        return decide_preflop_hu(state, code)
    scenario = preflop_scenario(state)
    pos = state["position"]
    owed = state["amount_owed"]
    if scenario == "open":
        open_range = RFI_BY_POS.get(pos, EARLY_OPEN)
        f = range_freq(open_range, code)
        if state["table_size"] <= 3:
            f *= 1.08
        if state["table_size"] >= 6:
            f *= 0.92
        if state["stack_bb"] <= 18 and f < 0.90:
            f *= 0.70
        if mix(state, "rfi", clamp(f, 0, 1)):
            limpers = sum(1 for e in state["action_log"] if action_name(e) == "call")
            return {"action": "raise", "amount": safe_raise_amount(state, BIG_BLIND * (2.40 + 0.35 * limpers))}
        return {"action": "check"} if state["can_check"] else {"action": "fold"}
    if scenario == "face_open":
        agg = last_aggressor_seat(state)
        agg_pos = opponent_position(state, agg)
        open_ratio = state["current_bet"] / BIG_BLIND
        three_freq = range_freq(THREEBET_BY_POS.get((pos, agg_pos), {}), code)
        if code not in {"AA", "KK", "QQ", "JJ", "TT", "AKs", "AKo", "AQs", "AQo", "KQs"}:
            three_freq = adjusted_frequency(state, three_freq, "mixed_3bet", open_ratio)
        else:
            three_freq = adjusted_frequency(state, three_freq, "value_3bet", open_ratio)
        if mix(state, "threebet", three_freq):
            mult = 3.05 if pos in ("CO", "BTN") else 3.35
            return {"action": "raise", "amount": safe_raise_amount(state, state["current_bet"] * mult)}
        call_freq = range_freq(CALL_BY_POS.get((pos, agg_pos), {}), code)
        if open_ratio <= 2.75:
            call_freq *= small_open_factor(open_ratio)
        risk_cap = 0.16 if state["active_opponents"] <= 2 else 0.12
        if call_freq > 0 and stack_risked_pct(state, owed) <= risk_cap:
            return {"action": "call"}
        return {"action": "check"} if state["can_check"] else {"action": "fold"}
    if scenario == "face_3bet_as_raiser":
        risk = stack_risked_pct(state, owed)
        if state["stack_bb"] <= 35:
            if code in TIGHT_MONSTERS:
                return {"action": "all_in"}
            if code in {"JJ", "TT", "AQs", "AKo"} and risk <= 0.15:
                return {"action": "call"}
            return {"action": "fold"}
        if range_freq(FOURBET_VALUE, code) > 0:
            return {"action": "raise", "amount": safe_raise_amount(state, state["current_bet"] * 2.25)}
        if code in {"JJ", "TT", "AQs", "AKo"} and risk <= 0.15:
            return {"action": "call"}
        return {"action": "fold"}
    if scenario == "face_3bet_cold":
        if code in TIGHT_MONSTERS:
            return {"action": "all_in"}
        if code in {"JJ", "AKo", "AQs"} and stack_risked_pct(state, owed) <= 0.13:
            return {"action": "call"}
        return {"action": "check"} if state["can_check"] else {"action": "fold"}
    if range_freq(FIVEBET_VALUE, code) > 0 or code in PURE_MONSTERS:
        return {"action": "all_in"}
    return {"action": "check"} if state["can_check"] else {"action": "fold"}


def estimate_equity(state, rng, deadline):
    hole = state["your_cards"]
    board = state["community_cards"]
    street = state["street"]
    sims = CFG["flop_sims"] if street == "flop" else CFG["turn_sims"] if street == "turn" else CFG["river_sims"]
    n_opp = min(3, state["active_opponents"])
    raw = equity_vs_random(hole, board, opponents=n_opp, sims=sims, rng=rng, deadline=deadline)
    agg = last_aggressor_seat(state)
    if state["hero_seat"] is not None and agg is not None and state["active_opponents"] == 1 and len(board) >= 3 and time.time() < deadline - 0.20:
        villain = aggressor_likely_range(state, agg)
        ranged = equity_vs_range(hole, board, villain, sims=170, rng=rng, deadline=deadline) if villain else None
        if ranged is not None:
            weight = 0.75 if current_hand_line(state) in ("overbet", "allin", "check_raise") else 0.65
            return clamp(weight * ranged + (1.0 - weight) * raw, 0.0, 1.0)
    return raw


def river_required_equity(state, danger, made):
    owed = min(state["amount_owed"], state["your_stack"])
    pot = max(1, state["pot"])
    bet_frac = owed / pot
    required = owed / max(1, pot + owed) + 0.10
    line = current_hand_line(state)
    if bet_frac <= 0.33:
        required = min(required, 0.48)
    if bet_frac >= 0.75:
        required += 0.10
    if bet_frac >= 1.0:
        required += 0.16
    if danger > 0.55:
        required += 0.04
    if made in ("high", "board_pair"):
        required = max(required, 0.52)
    elif made == "pair":
        required = max(required, 0.55)
    elif made in ("top_pair", "over_pair") and line in ("double_barrel", "triple_barrel", "overbet", "allin", "check_raise"):
        required = max(required, 0.82)
    elif made in ("two_pair", "trips", "straight", "flush", "full", "quads"):
        required -= 0.04
    return clamp(required, 0.25, 0.90)


def value_bet_size(base, state, made, danger):
    if current_hand_call_count(state) >= 2 and made in ("two_pair", "trips", "straight", "flush", "full", "quads") and danger <= 0.60:
        return min(0.70, base + 0.08)
    return base


def decide_river(state, adjusted, made, danger):
    owed = state["amount_owed"]
    pot = state["pot"]
    risk = stack_risked_pct(state, owed)
    if owed > 0:
        required = river_required_equity(state, danger, made)
        if made in ("straight", "flush", "full", "quads") and adjusted >= 0.90 and risk <= 0.18:
            return {"action": "raise", "amount": safe_raise_amount(state, state["current_bet"] + pot * 0.42)}
        return {"action": "call"} if adjusted >= required else {"action": "fold"}
    if made in ("two_pair", "trips", "straight", "flush", "full", "quads") and adjusted >= 0.72:
        size = value_bet_size(0.55, state, made, danger)
        return {"action": "raise", "amount": safe_raise_amount(state, state["current_bet"] + pot * size)}
    if made in ("top_pair", "over_pair") and danger < 0.45 and adjusted >= 0.78:
        return {"action": "raise", "amount": safe_raise_amount(state, state["current_bet"] + pot * 0.32)}
    return {"action": "check"}


def barrel_guard(state, made, adjusted, bet_frac, risk):
    line = current_hand_line(state)
    if line not in ("double_barrel", "triple_barrel", "overbet", "allin", "check_raise"):
        return False
    if made in ("high", "board_pair"):
        return adjusted < 0.70
    if made == "pair":
        return adjusted < 0.76
    if made in ("top_pair", "over_pair"):
        if state["street"] == "turn" and risk > 0.20 and adjusted < 0.82:
            return True
        if state["street"] == "river" and bet_frac >= 0.50 and adjusted < 0.82:
            return True
        if state["street"] == "river" and bet_frac >= 0.75 and adjusted < 0.86:
            return True
    if line == "check_raise":
        if made in ("high", "board_pair"):
            return True
        if made in ("pair", "top_pair", "over_pair") and adjusted < 0.76:
            return True
    return False


def small_bet_defend(state, made, adjusted, pot_odds, danger):
    bet_frac = state["amount_owed"] / max(1, state["pot"])
    risk = stack_risked_pct(state, state["amount_owed"])
    if state["table_size"] != 2 or bet_frac > 0.33 or risk > 0.12:
        return None
    if made in ("pair", "top_pair", "over_pair", "two_pair", "trips", "straight", "flush", "full", "quads"):
        if state["street"] == "river" and made == "pair":
            return adjusted >= max(0.55, pot_odds + 0.08)
        return True
    if strong_draw(state["your_cards"], state["community_cards"]) and state["street"] != "river":
        return adjusted >= pot_odds + 0.04
    if state["street"] == "river" and made in ("high", "board_pair"):
        return adjusted >= max(0.52, pot_odds + 0.08)
    return adjusted >= pot_odds + 0.08 and made not in ("high", "board_pair")


def decide_postflop(state, rng, deadline):
    hole = state["your_cards"]
    board = state["community_cards"]
    pot = state["pot"]
    owed = state["amount_owed"]
    raw_equity = estimate_equity(state, rng, deadline)
    made = hero_made_class(hole, board)
    effective_made = "high" if made == "board_pair" else made
    danger = board_danger(board)
    adjusted = clamp(raw_equity + draw_potential(hole, board) - line_pressure(state, danger, effective_made), 0.0, 1.0)
    risk = stack_risked_pct(state, owed)
    bet_frac = owed / max(1, pot)

    if time.time() > deadline:
        return fallback_action(state)

    if state["street"] == "river":
        return decide_river(state, adjusted, effective_made, danger)

    if state["can_check"]:
        if adjusted >= CFG["value_eq"]:
            size = 0.58 if danger > 0.45 else 0.48
            size = value_bet_size(size, state, effective_made, danger)
            return {"action": "raise", "amount": safe_raise_amount(state, state["current_bet"] + pot * size)}
        if state["street"] == "flop" and state["table_size"] == 2 and current_hand_line(state) == "passive":
            tex = board_features(board)
            cbet = 0.52 - 0.12 * tex["paired"] - 0.16 * tex["monotone"] - 0.10 * tex["connected"] + 0.08 * tex["high"]
            cbet = clamp(cbet, 0.0, 0.70)
            if state["stack_bb"] <= 35:
                cbet *= 0.60
            if board_texture(board) == "wet" and adjusted < CFG["thin_eq"]:
                cbet *= 0.55
            if mix(state, "cbet", cbet):
                return {"action": "raise", "amount": safe_raise_amount(state, state["current_bet"] + pot * 0.34)}
        if adjusted >= CFG["thin_eq"] and effective_made not in ("high", "board_pair") and state["active_opponents"] <= 1:
            return {"action": "raise", "amount": safe_raise_amount(state, state["current_bet"] + pot * 0.32)}
        return {"action": "check"}

    if owed <= 0:
        return {"action": "check"}

    if barrel_guard(state, effective_made, adjusted, bet_frac, risk):
        return {"action": "fold"}
    if owed > state["your_stack"] * 0.40 and adjusted < 0.88:
        return {"action": "fold"}
    if owed > state["your_stack"] * 0.25 and adjusted < 0.78:
        return {"action": "fold"}

    effective_owed = min(owed, state["your_stack"])
    callable_pot = pot - max(0, owed - effective_owed)
    pot_odds = effective_owed / max(1, callable_pot + effective_owed)
    small_defense = small_bet_defend(state, effective_made, adjusted, pot_odds, danger)
    if small_defense is True:
        return {"action": "call"}
    if small_defense is False:
        return {"action": "fold"}

    margin = CFG["call_margin_hu"] if state["table_size"] == 2 else CFG["call_margin_multi"]
    required = pot_odds + margin + min(0.07, danger * 0.08)
    if risk > 0.25:
        required += 0.08
    if state["street"] == "turn":
        required += 0.03
    if effective_made in ("high", "board_pair"):
        required += 0.05

    if adjusted >= CFG["raise_eq"] and risk <= 0.18 and effective_made in ("two_pair", "trips", "straight", "flush", "full", "quads") and current_hand_line(state) != "check_raise":
        return {"action": "raise", "amount": safe_raise_amount(state, state["current_bet"] + (pot + owed) * 0.45)}
    if adjusted >= required:
        return {"action": "call"}
    if strong_draw(hole, board) and risk <= 0.08 and adjusted >= required - 0.05 and state["street"] != "river":
        return {"action": "call"}
    return {"action": "fold"}


def decide(game_state: dict) -> dict:
    global EQUITY_CACHE
    EQUITY_CACHE = {}
    started = time.time()
    try:
        state = build_state(game_state)
        deadline = started + TIME_BUDGET
        rng = random.Random(stable_seed(state, "rng"))
        code = hand_code(state["your_cards"])
        if state["street"] == "preflop":
            action = decide_preflop(state, code)
        else:
            action = decide_postflop(state, rng, deadline)
        if time.time() > deadline:
            return fallback_action(state)
        return sanitize_action(action, state)
    except Exception:
        try:
            return fallback_action(build_state(game_state))
        except Exception:
            return {"action": "fold"}
