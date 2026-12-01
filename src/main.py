from __future__ import annotations

import asyncio
import re
from datetime import datetime, timedelta, timezone
from typing import Any
import httpx
from apify import Actor

API_URL = "https://www.saferproducts.gov/RestWebServices/Recall"


def clean_str(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def to_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool) or value is None:
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(float(value.strip().replace(",", "")))
        except ValueError:
            return default
    return default


def normalize_date(value: Any) -> str:
    text = clean_str(value)
    if len(text) >= 10 and re.match(r"^\d{4}-\d{2}-\d{2}", text):
        return text[:10]
    return text


def extract_unique_field(items: Any, keys: tuple[str, ...]) -> list[str]:
    if not isinstance(items, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for entry in items:
        if not isinstance(entry, dict):
            continue
        val = ""
        for k in keys:
            candidate = clean_str(entry.get(k))
            if candidate:
                val = candidate
                break
        if val and val.lower() not in seen:
            seen.add(val.lower())
            out.append(val)
    return out


def parse_units_estimate(units_texts: list[str]) -> int | None:
    best: int | None = None
    for text in units_texts:
        if not text:
            continue
        m_mil = re.search(r"(\d+(?:\.\d+)?)\s*million\b", text, re.IGNORECASE)
        if m_mil:
            val = int(round(float(m_mil.group(1)) * 1_000_000))
            best = max(best or 0, val)
            continue
        m_thou = re.search(r"(\d+(?:\.\d+)?)\s*thousand\b", text, re.IGNORECASE)
        if m_thou:
            val = int(round(float(m_thou.group(1)) * 1_000))
            best = max(best or 0, val)
            continue
        nums = re.findall(r"\b\d{1,3}(?:,\d{3})+|\b\d+\b", text)
        if nums:
            try:
                val = int(nums[0].replace(",", ""))
                if val > 0:
                    best = max(best or 0, val)
            except ValueError:
                pass
    return best


def detect_reported_injuries(injuries: list[str]) -> bool:
    if not injuries:
        return False
    combined = " ".join(injuries).lower().strip()
    if not combined:
        return False
    no_injury_patterns = (
        r"^none\b",
        r"^none\s+reported\.?$",
        r"^no\s+injuries\b",
        r"^no\s+incidents\s+or\s+injuries\b",
        r"^there\s+have\s+been\s+no\s+reports\s+of\s+injuries\b",
        r"\bnone\s+reported\b",
        r"\bno\s+injuries\s+(?:have\s+been\s+)?reported\b",
    )
    if any(re.search(pat, combined) for pat in no_injury_patterns):
        if re.search(r"\b(?:received|reports?\s+of|reported)\s+\d+|\binjur(?:y|ies)\s+include\b|\bburns?\b|\blaceration", combined):
            return True
        return False
    return True


def transform_recall(item: dict[str, Any]) -> dict[str, Any]:
    recall_id = clean_str(item.get("RecallID"))
    recall_num = clean_str(item.get("RecallNumber"))

    raw_products = item.get("Products")
    products_list = [p for p in raw_products if isinstance(p, dict)] if isinstance(raw_products, list) else []

    product_names: list[str] = []
    product_models: list[str] = []
    product_types: list[str] = []
    units_texts: list[str] = []

    for p in products_list:
        pname = clean_str(p.get("Name"))
        if pname and pname not in product_names:
            product_names.append(pname)
        pmodel = clean_str(p.get("Model"))
        if pmodel and pmodel not in product_models:
            product_models.append(pmodel)
        ptype = clean_str(p.get("Type"))
        if ptype and ptype not in product_types:
            product_types.append(ptype)
        units = clean_str(p.get("NumberOfUnits"))
        if units and units not in units_texts:
            units_texts.append(units)

    upcs = extract_unique_field(item.get("ProductUPCs"), ("UPC",))
    hazards = extract_unique_field(item.get("Hazards"), ("Name", "HazardType"))
    remedies = extract_unique_field(item.get("Remedies"), ("Name",))
    remedy_options = extract_unique_field(item.get("RemedyOptions"), ("Option", "Name"))
    injuries = extract_unique_field(item.get("Injuries"), ("Name",))
    manufacturers = extract_unique_field(item.get("Manufacturers"), ("Name",))
    importers = extract_unique_field(item.get("Importers"), ("Name",))
    distributors = extract_unique_field(item.get("Distributors"), ("Name",))
    retailers = extract_unique_field(item.get("Retailers"), ("Name",))
    countries = extract_unique_field(item.get("ManufacturerCountries"), ("Country", "Name"))
    images = extract_unique_field(item.get("Images"), ("URL",))
    inconjunctions = extract_unique_field(item.get("Inconjunctions"), ("URL",))

    units_joined = "; ".join(units_texts[:3])
    units_est = parse_units_estimate(units_texts)

    return {
        "recallId": recall_id,
        "recallNumber": recall_num,
        "recallDate": normalize_date(item.get("RecallDate")),
        "lastPublishDate": normalize_date(item.get("LastPublishDate")),
        "title": clean_str(item.get("Title")),
        "description": clean_str(item.get("Description"))[:3500],
        "productNames": product_names[:15],
        "productNamesSummary": ", ".join(product_names[:5]),
        "productModels": product_models[:15],
        "productTypes": product_types[:10],
        "productUpcs": upcs[:30],
        "upcCount": len(upcs),
        "unitsAffectedText": units_joined,
        "unitsAffectedEstimate": units_est,
        "hazards": hazards[:10],
        "hazardsSummary": "; ".join(hazards[:3]),
        "injuries": injuries[:10],
        "hasReportedInjuries": detect_reported_injuries(injuries),
        "remedies": remedies[:10],
        "remedyOptions": remedy_options[:10],
        "remedyOptionsSummary": ", ".join(remedy_options[:5]),
        "manufacturers": manufacturers[:10],
        "manufacturersSummary": ", ".join(manufacturers[:4]),
        "importers": importers[:10],
        "distributors": distributors[:10],
        "retailers": retailers[:10],
        "retailersSummary": ", ".join(retailers[:4]),
        "soldAtLabel": clean_str(item.get("SoldAtLabel")),
        "manufacturerCountries": countries[:10],
        "consumerContact": clean_str(item.get("ConsumerContact"))[:1000],
        "imageUrl": images[0] if images else "",
        "allImageUrls": images[:10],
        "inconjunctionUrls": inconjunctions[:5],
        "recallUrl": clean_str(item.get("URL")),
    }


async def fetch_recalls_with_retry(
    client: httpx.AsyncClient,
    params: dict[str, Any],
) -> list[dict[str, Any]]:
    req_params = {"format": "json", **params}
    for attempt in range(1, 4):
        try:
            resp = await client.get(API_URL, params=req_params)
            if resp.status_code in {429, 500, 502, 503, 504}:
                await asyncio.sleep(1.5 * attempt)
                continue
            resp.raise_for_status()
            payload = resp.json()
            if isinstance(payload, list):
                return [x for x in payload if isinstance(x, dict) and (x.get("RecallID") or x.get("RecallNumber"))]
            return []
        except Exception as exc:
            if attempt == 3:
                Actor.log.warning(f"CPSC Recall API request failed with params {params}: {exc}")
                return []
            await asyncio.sleep(1.0 * attempt)
    return []


async def main() -> None:
    async with Actor:
        actor_input = await Actor.get_input() or {}

        raw_nums = actor_input.get("recallNumbers")
        direct_nums: list[str] = []
        seen_direct: set[str] = set()
        if isinstance(raw_nums, list):
            for entry in raw_nums:
                cleaned = clean_str(entry)
                if cleaned and cleaned.lower() not in seen_direct:
                    seen_direct.add(cleaned.lower())
                    direct_nums.append(cleaned)

        keyword = clean_str(actor_input.get("keyword"))
        manufacturer = clean_str(actor_input.get("manufacturer"))
        retailer = clean_str(actor_input.get("retailer"))
        hazard = clean_str(actor_input.get("hazard"))
        product_type = clean_str(actor_input.get("productType"))
        country = clean_str(actor_input.get("manufacturerCountry"))
        upc = clean_str(actor_input.get("upc"))
        recalled_within_days = max(0, min(to_int(actor_input.get("recalledWithinDays"), 180), 3650))
        only_with_upc = bool(actor_input.get("onlyWithUpc", False))
        only_with_injuries = bool(actor_input.get("onlyWithInjuries", False))

        sort_by = clean_str(actor_input.get("sortBy")).lower() or "date_desc"
        if sort_by not in {"date_desc", "units_desc", "date_asc"}:
            sort_by = "date_desc"

        max_items = max(1, min(to_int(actor_input.get("maxItems"), 100), 2000))

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
        }

        raw_records: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        async with httpx.AsyncClient(timeout=35.0, follow_redirects=True, headers=headers) as client:
            if direct_nums:
                sem = asyncio.Semaphore(5)

                async def fetch_one(rnum: str) -> list[dict[str, Any]]:
                    async with sem:
                        return await fetch_recalls_with_retry(client, {"RecallNumber": rnum})

                batches = await asyncio.gather(*(fetch_one(rn) for rn in direct_nums[:max_items]))
                for batch in batches:
                    for item in batch:
                        rid = clean_str(item.get("RecallID") or item.get("RecallNumber"))
                        if rid and rid not in seen_ids:
                            seen_ids.add(rid)
                            raw_records.append(item)
            else:
                base_params: dict[str, Any] = {}
                if manufacturer:
                    base_params["Manufacturer"] = manufacturer
                if retailer:
                    base_params["Retailer"] = retailer
                if hazard:
                    base_params["Hazard"] = hazard
                if product_type:
                    base_params["ProductType"] = product_type
                if country:
                    base_params["ManufacturerCountry"] = country
                if upc:
                    base_params["UPC"] = upc

                has_narrow_filter = bool(keyword or base_params)
                if recalled_within_days > 0:
                    cutoff = (datetime.now(timezone.utc) - timedelta(days=recalled_within_days)).strftime("%Y-%m-%d")
                    base_params["RecallDateStart"] = cutoff
                elif not has_narrow_filter:
                    cutoff = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%d")
                    base_params["RecallDateStart"] = cutoff

                if keyword:
                    b1, b2 = await asyncio.gather(
                        fetch_recalls_with_retry(client, {**base_params, "ProductName": keyword}),
                        fetch_recalls_with_retry(client, {**base_params, "RecallTitle": keyword}),
                    )
                    for item in [*b1, *b2]:
                        rid = clean_str(item.get("RecallID") or item.get("RecallNumber"))
                        if rid and rid not in seen_ids:
                            seen_ids.add(rid)
                            raw_records.append(item)
                else:
                    batch = await fetch_recalls_with_retry(client, base_params)
                    for item in batch:
                        rid = clean_str(item.get("RecallID") or item.get("RecallNumber"))
                        if rid and rid not in seen_ids:
                            seen_ids.add(rid)
                            raw_records.append(item)

        records: list[dict[str, Any]] = []
        for item in raw_records:
            rec = transform_recall(item)
            if only_with_upc and rec["upcCount"] == 0:
                continue
            if only_with_injuries and not rec["hasReportedInjuries"]:
                continue
            records.append(rec)

        if sort_by == "units_desc":
            records.sort(key=lambda r: (r.get("unitsAffectedEstimate") or 0, r.get("recallDate") or ""), reverse=True)
        elif sort_by == "date_asc":
            records.sort(key=lambda r: r.get("recallDate") or "")
        else:
            records.sort(key=lambda r: r.get("recallDate") or "", reverse=True)

        final_records = records[:max_items]

        chunk_size = 200
        for i in range(0, len(final_records), chunk_size):
            await Actor.push_data(final_records[i : i + chunk_size])

        Actor.log.info(
            f"Extraction complete: fetched {len(raw_records)} CPSC recalls, matched {len(records)}, exported {len(final_records)} records."
        )
