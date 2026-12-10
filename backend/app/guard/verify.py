"""Source verification + coordinated-hype detection.

Rules for a *material* claim (fraud, default, raid, resignation, rate change, merger...):
  accepted only if a tier-1 (official) source supports it, OR >= 2 independent
  tier-2 outlets report it. Otherwise: quarantined as 'unverified'.
Hype: MinHash near-duplicate clusters across items = coordinated posting.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from ..data.documents import TIER_MAJOR, TIER_OFFICIAL, TIER_UNVERIFIED, Document

MATERIAL = re.compile(
    r"\b(fraud|scam|default|insolven|bankrupt|raid|probe|arrest|resign|ban(ned)?|"
    r"penalt|suspend|delist|merger|acqui|takeover|downgrade|rate (hike|cut)|repo rate|"
    r"guidance cut|accounting irregular|whistleblow|sebi order|crash|collapse)\w*",
    re.I,
)
HYPE = re.compile(
    r"(multibagger|sure.?shot|guaranteed|100%|10x|to the moon|🚀|buy now|"
    r"don'?t miss|last chance|insider tip|jackpot|target \d+ (in|within) \d+ days)",
    re.I,
)


@dataclass
class Verification:
    status: str  # accepted | quarantined
    material: bool
    reasons: list[str] = field(default_factory=list)
    corroborating: list[dict] = field(default_factory=list)


def _similar(a: str, b: str) -> float:
    return fuzz.token_set_ratio(a.lower(), b.lower()) / 100.0


def _corroborating(item: Document, text: str, corpus: list[Document], require_material: bool = True) -> list[dict]:
    """Accepted documents about the same company that report a similar event (material, when the claim is material)."""
    out = []
    for d in corpus:
        if d.doc_id == item.doc_id or d.status != "accepted":
            continue
        if item.tickers and d.tickers and not set(item.tickers) & set(d.tickers):
            continue
        other = f"{d.title} {d.text}"
        sim = _similar(text, other)
        if sim >= 0.55 and (not require_material or MATERIAL.search(other)):
            out.append({"doc_id": d.doc_id, "source": d.source, "tier": d.tier, "title": d.title, "similarity": round(sim, 2)})
    return out


def verify(item: Document, corpus: list[Document]) -> Verification:
    """Accept official or corroborated material claims; quarantine unverified ones and hype."""
    text = f"{item.title} {item.text}"
    material = bool(MATERIAL.search(text))
    reasons: list[str] = []

    if HYPE.search(text):
        reasons.append("hype-language")

    if item.tier == TIER_OFFICIAL:
        return Verification("accepted", material, [*reasons, "official-source"])

    # Something a person pasted in from a forward or an unknown source needs corroboration even when it
    # sounds harmless: "unverified" must never be shown to the user as "verified".
    unvetted_feed = item.kind == "feed" and item.tier >= TIER_UNVERIFIED
    if not material and not unvetted_feed:
        # Non-material news from a known outlet may be used, but hype-language items are excluded.
        if "hype-language" in reasons:
            return Verification("quarantined", material, reasons)
        return Verification("accepted", material, reasons)

    # Material claim from a non-official source: look for corroboration.
    corroborating = _corroborating(item, text, corpus, require_material=material)
    official = [c for c in corroborating if c["tier"] == TIER_OFFICIAL]
    majors = {c["source"] for c in corroborating if c["tier"] == TIER_MAJOR}
    if official:
        return Verification("accepted", True, [*reasons, "confirmed-by-official-source"], corroborating)
    if len(majors) >= 2:
        return Verification("accepted", material, [*reasons, "confirmed-by-2-major-outlets"], corroborating)
    if material:
        reasons.append("material-claim-unverified: no official source and fewer than 2 independent major outlets")
    else:
        reasons.append("unverified-source: a forward or unknown source, and no official filing or major outlet reports it")
    return Verification("quarantined", material, reasons, corroborating)


def hype_clusters(items: list[Document], threshold: float = 0.8) -> list[list[str]]:
    """Near-duplicate clusters via MinHash LSH. Clusters of >=3 = coordinated posting."""
    from datasketch import MinHash, MinHashLSH

    lsh = MinHashLSH(threshold=threshold, num_perm=64)
    hashes = {}
    for d in items:
        words = re.findall(r"\w+", f"{d.title} {d.text}".lower())
        shingles = {" ".join(words[i : i + 3]) for i in range(max(1, len(words) - 2))}
        m = MinHash(num_perm=64)
        for s in shingles:
            m.update(s.encode())
        hashes[d.doc_id] = m
        lsh.insert(d.doc_id, m)
    seen, clusters = set(), []
    for doc_id, m in hashes.items():
        if doc_id in seen:
            continue
        group = set(lsh.query(m))
        seen |= group
        if len(group) >= 3:
            clusters.append(sorted(group))
    return clusters
