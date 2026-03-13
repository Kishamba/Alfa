from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


RUNS_DIR = Path("generated_artifacts/ipo_runs")


class BrowserService:
    def __init__(self) -> None:
        RUNS_DIR.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def is_probably_url(value: str) -> bool:
        parsed = urlparse(value.strip())
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)

    def resolve_ipo_target_url(
        self,
        *,
        primary: str | None = None,
        platform: str | None = None,
        source: str | None = None,
        execution_notes: str | None = None,
    ) -> str:
        candidates = [primary or "", execution_notes or "", platform or "", source or ""]
        for candidate in candidates:
            if not candidate:
                continue
            if self.is_probably_url(candidate):
                return candidate.strip()

        lowered = " ".join(candidates).lower()
        if "galxe" in lowered:
            return "https://galxe.com"
        if "zealy" in lowered:
            return "https://zealy.io"
        if "layer3" in lowered:
            return "https://layer3.xyz"
        if "taskon" in lowered:
            return "https://taskon.xyz"
        if "coinlist" in lowered:
            return "https://coinlist.co"
        if "intract" in lowered:
            return "https://www.intract.io"
        if "quest" in lowered or "airdrop" in lowered or "testnet" in lowered:
            return "https://galxe.com"
        return "https://example.com"

    def capture_page_summary(self, url: str) -> dict[str, Any]:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, wait_until="networkidle")
            title = page.title()
            content = page.locator("body").inner_text()[:2000]
            browser.close()
        return {"url": url, "title": title, "content_preview": content}

    @staticmethod
    def build_wallet_profile(wallet_address: str, wallet_label: str) -> dict[str, Any]:
        masked_address = ""
        if wallet_address:
            masked_address = f"{wallet_address[:6]}...{wallet_address[-4:]}" if len(wallet_address) > 10 else wallet_address
        return {
            "label": wallet_label or "operator-wallet",
            "configured": bool(wallet_address),
            "address_masked": masked_address,
        }

    @staticmethod
    def _extract_clickable_labels(page: Any, limit: int = 40) -> list[str]:
        labels: list[str] = []
        seen: set[str] = set()
        for selector in ("button", "a", "[role='button']"):
            locator = page.locator(selector)
            count = min(locator.count(), limit)
            for index in range(count):
                text = locator.nth(index).inner_text().strip()
                if not text:
                    continue
                compact = " ".join(text.split())[:120]
                if compact and compact not in seen:
                    labels.append(compact)
                    seen.add(compact)
        return labels

    @staticmethod
    def _collect_candidate_actions(labels: list[str]) -> dict[str, list[str]]:
        wallet = [label for label in labels if any(token in label.lower() for token in ["wallet", "connect", "sign in"])]
        social = [label for label in labels if any(token in label.lower() for token in ["follow", "join", "discord", "twitter", "x ", "telegram"])]
        proof = [label for label in labels if any(token in label.lower() for token in ["proof", "upload", "submit", "verify"])]
        quest = [label for label in labels if any(token in label.lower() for token in ["quest", "launch app", "start", "explore", "continue"])]
        return {
            "wallet_actions": wallet[:8],
            "social_actions": social[:8],
            "proof_actions": proof[:8],
            "quest_actions": quest[:8],
        }

    @staticmethod
    def _detect_auth_state(content: str, labels: list[str]) -> dict[str, Any]:
        joined = " ".join(labels).lower()
        lowered = content.lower()
        positive_tokens = ["profile", "dashboard", "logout", "my quests", "points", "passport"]
        negative_tokens = ["sign in", "log in", "connect wallet"]
        authenticated = any(token in lowered or token in joined for token in positive_tokens) and not any(
            token in joined for token in negative_tokens
        )
        return {
            "authenticated": authenticated,
            "signals": [token for token in positive_tokens if token in lowered or token in joined],
        }

    @staticmethod
    def _discover_campaign_links(page: Any, limit: int = 8) -> list[dict[str, str]]:
        campaigns: list[dict[str, str]] = []
        seen: set[str] = set()
        locator = page.locator("a[href*='/quest/'], a[href*='/campaign/'], a[href*='/explore/']")
        count = min(locator.count(), 40)
        generic_titles = {"quests", "spaces", "all", "explore"}
        for index in range(count):
            item = locator.nth(index)
            href = item.get_attribute("href") or ""
            text = " ".join(item.inner_text().split())[:140]
            if not href or href in seen:
                continue
            if not text:
                text = href
            normalized = text.strip().lower()
            if normalized in generic_titles and "/explore/" not in href:
                continue
            campaigns.append({"title": text, "url": href})
            seen.add(href)
            if len(campaigns) >= limit:
                break
        return campaigns

    @staticmethod
    def _score_campaign_candidate(candidate: dict[str, str]) -> tuple[int, int, int]:
        title = candidate.get("title", "").lower()
        url = candidate.get("url", "").lower()
        generic_penalty = 1 if any(token == title.strip() for token in ["quests", "spaces", "explore"]) else 0
        reward_bonus = 1 if any(token in title for token in ["usdc", "usdt", "points", "reward", "whitelist", "token"]) else 0
        specificity = 1 if "/quest/" in url and "/explore/" not in url and "/spaces" not in url else 0
        return (specificity, reward_bonus, -generic_penalty)

    def _select_campaign_candidate(self, candidates: list[dict[str, str]]) -> dict[str, str] | None:
        filtered = [
            candidate
            for candidate in candidates
            if "/quest/explore" not in candidate.get("url", "").lower()
            and candidate.get("title", "").strip().lower() not in {"quests", "spaces", "explore"}
        ]
        pool = filtered or candidates
        if not pool:
            return None
        ranked = sorted(pool, key=self._score_campaign_candidate, reverse=True)
        return ranked[0]

    @staticmethod
    def _parse_quest_detail(page: Any) -> dict[str, Any]:
        labels = BrowserService._extract_clickable_labels(page, limit=80)
        lowered = " ".join(labels).lower()
        task_actions = {
            "follow_actions": [label for label in labels if any(token in label.lower() for token in ["follow", "x ", "twitter"])][:10],
            "join_actions": [label for label in labels if any(token in label.lower() for token in ["join", "discord", "telegram"])][:10],
            "verify_actions": [label for label in labels if any(token in label.lower() for token in ["verify", "check", "eligible"])][:10],
            "claim_actions": [label for label in labels if any(token in label.lower() for token in ["claim", "mint", "redeem"])][:10],
            "proof_actions": [label for label in labels if any(token in label.lower() for token in ["proof", "upload", "submit"])][:10],
            "login_actions": [label for label in labels if any(token in label.lower() for token in ["log in", "sign in", "connect wallet"])][:10],
            "onboarding_actions": [
                label
                for label in labels
                if any(token in label.lower() for token in ["register", "bind", "go", "start", "trade", "enter"])
            ][:10],
            "payout_actions": [label for label in labels if any(token in label.lower() for token in ["withdraw", "claim reward"])][:10],
        }
        blockers = []
        if "connect wallet" in lowered:
            blockers.append("wallet_connection_required")
        if "log in" in lowered or "sign in" in lowered:
            blockers.append("platform_login_required")
        if "not eligible" in lowered:
            blockers.append("eligibility_gate")
        return {
            "task_actions": task_actions,
            "detail_blockers": blockers,
            "detail_title": page.title(),
            "detail_url": page.url,
            "detail_preview": page.locator("body").inner_text()[:2500],
        }

    @staticmethod
    def _attempt_platform_login(page: Any, context: Any, quest_detail: dict[str, Any], live_mode: bool) -> dict[str, Any] | None:
        if not live_mode:
            return None
        login_actions = quest_detail.get("task_actions", {}).get("login_actions", [])
        if not login_actions:
            return None
        label = login_actions[0]
        try:
            page.get_by_text(label, exact=False).first.click(timeout=5000)
            page.wait_for_timeout(2000)
            dialog_labels: list[str] = []
            dialog_locator = page.locator("[role='dialog']")
            if dialog_locator.count() > 0:
                for selector in ("button", "a", "[role='button']"):
                    locator = dialog_locator.locator(selector)
                    count = min(locator.count(), 20)
                    for index in range(count):
                        text = " ".join(locator.nth(index).inner_text().split())[:120]
                        if text and text not in dialog_labels:
                            dialog_labels.append(text)

                followup_action = ""
                preferred_labels = [
                    "Continue",
                    "Connect",
                    "Authorize",
                    "Confirm",
                    "Sign",
                    "Approve",
                    "Next",
                    "Done",
                ]
                for preferred in preferred_labels:
                    locator = dialog_locator.get_by_text(preferred, exact=False)
                    if locator.count() == 0:
                        continue
                    try:
                        locator.first.click(timeout=2500)
                        page.wait_for_timeout(1500)
                        followup_action = preferred
                        break
                    except Exception:
                        continue

            extension_attempt = BrowserService._handle_wallet_extension_pages(context)
            return {
                "status": "completed",
                "label": label,
                "result_url": page.url,
                "details": (
                    f"Executed platform login action '{label}'. "
                    + (f"Dialog controls: {', '.join(dialog_labels[:8])}. " if dialog_labels else "")
                    + (f"Follow-up action: {followup_action}." if followup_action else "")
                    + (f" Extension flow: {extension_attempt.get('details', '')}" if extension_attempt else "")
                ).strip(),
            }
        except Exception as exc:
            return {
                "status": "failed",
                "label": label,
                "result_url": page.url,
                "details": f"Platform login action '{label}' failed: {exc}",
            }

    @staticmethod
    def _dismiss_transient_overlays(page: Any) -> dict[str, Any] | None:
        overlay_selector = "[role='dialog'], [data-state='open']"
        details: list[str] = []
        status = "skipped"
        try:
            if page.locator(overlay_selector).count() == 0:
                return None

            page.keyboard.press("Escape")
            page.wait_for_timeout(500)
            details.append("Pressed Escape to dismiss overlay.")

            if page.locator(overlay_selector).count() == 0:
                status = "completed"
                return {"status": status, "details": " ".join(details), "result_url": page.url}

            close_labels = ["Close", "Done", "Cancel", "Skip", "Maybe later", "Not now", "Got it"]
            for label in close_labels:
                locator = page.get_by_text(label, exact=False)
                if locator.count() == 0:
                    continue
                try:
                    locator.first.click(timeout=1500)
                    page.wait_for_timeout(500)
                    details.append(f"Clicked overlay control '{label}'.")
                    if page.locator(overlay_selector).count() == 0:
                        status = "completed"
                        break
                except Exception:
                    continue

            if page.locator(overlay_selector).count() > 0:
                backdrop = page.locator("[aria-hidden='true'][data-state='open'], .bg-component-overlay")
                if backdrop.count() > 0:
                    try:
                        backdrop.first.click(position={"x": 10, "y": 10}, timeout=1500, force=True)
                        page.wait_for_timeout(500)
                        details.append("Clicked overlay backdrop.")
                    except Exception:
                        pass

            if page.locator(overlay_selector).count() == 0:
                status = "completed"
            else:
                status = "blocked"
                details.append("Overlay remained open after dismissal attempts.")
            return {"status": status, "details": " ".join(details), "result_url": page.url}
        except Exception as exc:
            return {
                "status": "failed",
                "details": f"Overlay dismissal failed: {exc}",
                "result_url": page.url,
            }

    @staticmethod
    def _handle_galxe_login_dialog(page: Any) -> dict[str, Any] | None:
        if page.locator("[role='dialog']").count() == 0:
            return None
        try:
            dialog = page.locator("[role='dialog']").first
            dialog_text = " ".join(dialog.inner_text().split())[:500]
        except Exception:
            dialog_text = ""

        selected_provider = ""
        provider_candidates = ["MetaMask", "WalletConnect", "Coinbase Wallet"]
        for provider in provider_candidates:
            try:
                locator = page.get_by_text(provider, exact=False)
                if locator.count() == 0:
                    continue
                locator.first.click(timeout=3000)
                page.wait_for_timeout(2500)
                selected_provider = provider
                break
            except Exception:
                continue

        return {
            "status": "completed" if selected_provider else "blocked",
            "details": (
                (f"Dialog preview: {dialog_text}. " if dialog_text else "")
                + (
                    f"Selected wallet provider '{selected_provider}'."
                    if selected_provider
                    else "Could not select any known wallet provider from the Galxe login dialog."
                )
            ).strip(),
            "result_url": page.url,
            "selected_provider": selected_provider,
        }

    @staticmethod
    def _handle_wallet_extension_pages(context: Any) -> dict[str, Any] | None:
        try:
            pages = list(context.pages)
        except Exception:
            return None

        page_summaries: list[str] = []
        acted_buttons: list[str] = []
        button_labels = ["Next", "Connect", "Approve", "Confirm", "Sign", "Got it", "OK"]

        for ext_page in pages:
            try:
                url = ext_page.url or ""
                title = ext_page.title() or ""
            except Exception:
                continue
            if not url.startswith("chrome-extension://") and "metamask" not in title.lower():
                continue

            page_summaries.append(f"{title or 'untitled'} @ {url[:120]}")
            try:
                ext_page.bring_to_front()
            except Exception:
                pass
            for label in button_labels:
                locator = ext_page.get_by_text(label, exact=False)
                if locator.count() == 0:
                    continue
                try:
                    locator.first.click(timeout=2500)
                    ext_page.wait_for_timeout(1000)
                    acted_buttons.append(label)
                except Exception:
                    continue

        if not page_summaries and not acted_buttons:
            return None

        return {
            "status": "completed" if acted_buttons else "observed",
            "details": (
                (f"Extension pages: {'; '.join(page_summaries[:4])}. " if page_summaries else "")
                + (f"Clicked buttons: {', '.join(acted_buttons)}." if acted_buttons else "No actionable extension button was clicked.")
            ).strip(),
        }

    @staticmethod
    def _attempt_quest_cta(context: Any, page: Any, candidate_actions: dict[str, list[str]], live_mode: bool) -> dict[str, Any] | None:
        if not live_mode:
            return None
        quest_actions = candidate_actions.get("quest_actions", [])
        preferred_order = ["launch app", "start airdrop hunting", "start earning now", "quests", "explore", "continue"]
        ranked: list[str] = []
        seen: set[str] = set()
        for preferred in preferred_order:
            for label in quest_actions:
                if preferred in label.lower() and label not in seen:
                    ranked.append(label)
                    seen.add(label)
        for label in quest_actions:
            if label not in seen:
                ranked.append(label)
                seen.add(label)

        for label in ranked:
            try:
                known_pages = set()
                for existing_page in list(context.pages):
                    try:
                        known_pages.add(existing_page)
                    except Exception:
                        continue
                before_url = page.url
                before_title = page.title()
                page.get_by_text(label, exact=False).first.click(timeout=5000)
                page.wait_for_timeout(2500)
                active_page = page
                for candidate_page in list(context.pages):
                    if candidate_page not in known_pages:
                        try:
                            candidate_page.wait_for_timeout(1000)
                            if candidate_page.url:
                                active_page = candidate_page
                                break
                        except Exception:
                            continue
                try:
                    active_page.wait_for_load_state("domcontentloaded", timeout=5000)
                except Exception:
                    pass
                result_url = active_page.url
                result_title = ""
                try:
                    result_title = active_page.title()
                except Exception:
                    result_title = ""
                navigation_changed = result_url != before_url or result_title != before_title or active_page is not page
                return {
                    "status": "completed",
                    "details": (
                        f"Clicked quest CTA '{label}' and reached {result_url}. "
                        + ("Detected post-click navigation change." if navigation_changed else "No visible route change after click.")
                    ).strip(),
                    "clicked_label": label,
                    "result_url": result_url,
                    "result_title": result_title,
                    "navigation_changed": navigation_changed,
                }
            except Exception:
                continue
        return {
            "status": "blocked",
            "details": "No safe quest CTA could be executed on this platform.",
            "clicked_label": "",
            "result_url": page.url,
        }

    @staticmethod
    def _click_actionable_control(context: Any, page: Any, label: str) -> dict[str, Any]:
        selectors = [
            f"a:has-text('{label}')",
            f"button:has-text('{label}')",
            f"[role='button']:has-text('{label}')",
            f"text={label}",
        ]
        last_error: Exception | None = None
        for selector in selectors:
            try:
                locator = page.locator(selector).first
                if locator.count() == 0:
                    continue
                before_url = page.url
                before_title = page.title()
                href = ""
                tag_name = ""
                try:
                    href = locator.get_attribute("href") or ""
                except Exception:
                    href = ""
                try:
                    tag_name = (locator.evaluate("node => node.tagName") or "").lower()
                except Exception:
                    tag_name = ""

                known_pages = list(context.pages)
                if href and tag_name == "a":
                    target_url = BrowserService._normalize_href(page.url, href)
                    page.goto(target_url, wait_until="domcontentloaded", timeout=20000)
                    page.wait_for_timeout(1500)
                    return {
                        "status": "completed",
                        "label": label,
                        "result_url": page.url,
                        "navigation_changed": page.url != before_url,
                        "details": f"Opened anchor for '{label}' via href {target_url}.",
                    }

                locator.click(timeout=5000)
                page.wait_for_timeout(1800)
                active_page = page
                for candidate_page in list(context.pages):
                    if candidate_page not in known_pages:
                        try:
                            candidate_page.wait_for_load_state("domcontentloaded", timeout=5000)
                        except Exception:
                            pass
                        active_page = candidate_page
                        break

                result_url = active_page.url
                result_title = ""
                try:
                    result_title = active_page.title()
                except Exception:
                    result_title = ""
                return {
                    "status": "completed",
                    "label": label,
                    "result_url": result_url,
                    "navigation_changed": active_page is not page or result_url != before_url or result_title != before_title,
                    "details": (
                        f"Clicked actionable control '{label}'. "
                        + ("Route changed after click." if active_page is not page or result_url != before_url else "Control clicked on current page.")
                    ),
                }
            except Exception as exc:
                last_error = exc
                continue
        return {
            "status": "failed",
            "label": label,
            "result_url": page.url,
            "navigation_changed": False,
            "details": f"No actionable control for '{label}' succeeded: {last_error}",
        }

    @staticmethod
    def _attempt_task_action(page: Any, quest_detail: dict[str, Any], live_mode: bool) -> dict[str, Any] | None:
        if not live_mode:
            return None
        task_actions = quest_detail.get("task_actions", {})
        current_url = page.url.lower()
        if "taskon.xyz/quest/" in current_url:
            short_cta_labels = ["Join", "Link & Verify", "Verify", "Start Earning", "Open", "Details", "Claim"]
        elif "taskon.xyz/trading-contest" in current_url:
            short_cta_labels = ["Register", "Bind", "Go", "Trade Now", "Open", "Details", "Claim"]
        else:
            short_cta_labels = ["Trade Now", "Claim", "Explore", "View All", "Login", "Join", "Open", "Details"]

        def maybe_attempt_followup(primary_label: str, primary_result: dict[str, Any]) -> dict[str, Any]:
            if "taskon.xyz/quest/" not in current_url or primary_result.get("navigation_changed"):
                return primary_result
            followup_priority: list[str] = []
            if primary_label == "Join":
                followup_priority = ["Link & Verify", "Discord", "Telegram"]
            elif primary_label == "Link & Verify":
                followup_priority = ["Discord", "Telegram"]
            if not followup_priority:
                return primary_result
            for followup_label in followup_priority:
                followup_locator = page.get_by_text(followup_label, exact=False)
                if followup_locator.count() == 0:
                    continue
                followup_result = BrowserService._click_actionable_control(page.context, page, followup_label)
                if followup_result.get("status") != "completed":
                    continue
                return {
                    "status": "completed",
                    "label": followup_label,
                    "result_url": followup_result.get("result_url", page.url),
                    "navigation_changed": followup_result.get("navigation_changed", False),
                    "details": (
                        f"{primary_result.get('details', '').strip()} "
                        f"Follow-up action '{followup_label}' also completed. "
                        f"{followup_result.get('details', '').strip()}"
                    ).strip(),
                }
            return primary_result

        for label in short_cta_labels:
            locator = page.get_by_text(label, exact=False)
            if locator.count() == 0:
                continue
            try:
                action_result = BrowserService._click_actionable_control(page.context, page, label)
                if action_result.get("status") != "completed":
                    continue
                action_result = maybe_attempt_followup(label, action_result)
                return {
                    "status": "completed",
                    "action_group": "short_cta",
                    "label": action_result.get("label", label),
                    "result_url": action_result.get("result_url", page.url),
                    "details": action_result.get("details", f"Executed short CTA '{label}'."),
                }
            except Exception:
                continue
        onboarding_priority = ["Register", "Bind", "Go", "Start", "Trade", "Enter", "Withdraw"]
        for preferred in onboarding_priority:
            locator = page.get_by_text(preferred, exact=False)
            if locator.count() == 0:
                continue
            try:
                action_result = BrowserService._click_actionable_control(page.context, page, preferred)
                if action_result.get("status") != "completed":
                    continue
                return {
                    "status": "completed",
                    "action_group": "onboarding_actions",
                    "label": preferred,
                    "result_url": action_result.get("result_url", page.url),
                    "details": action_result.get("details", f"Executed onboarding CTA '{preferred}'."),
                }
            except Exception:
                continue
        for group in ("onboarding_actions", "follow_actions", "join_actions", "verify_actions", "claim_actions", "payout_actions"):
            candidates = task_actions.get(group, [])
            if not candidates:
                continue
            label = next((item for item in candidates if len(item) <= 80), candidates[0])
            try:
                action_result = BrowserService._click_actionable_control(page.context, page, label)
                if action_result.get("status") != "completed":
                    raise RuntimeError(action_result.get("details", "Task action did not complete."))
                action_result = maybe_attempt_followup(label, action_result)
                return {
                    "status": "completed",
                    "action_group": group,
                    "label": action_result.get("label", label),
                    "result_url": action_result.get("result_url", page.url),
                    "details": action_result.get("details", f"Executed task action '{label}' from {group}."),
                }
            except Exception as exc:
                if group in {"follow_actions", "join_actions", "verify_actions"}:
                    wallet_dialog_attempt = BrowserService._handle_galxe_login_dialog(page)
                    if wallet_dialog_attempt and wallet_dialog_attempt.get("status") == "completed":
                        try:
                            page.wait_for_timeout(2000)
                            page.get_by_text(label, exact=False).first.click(timeout=5000)
                            page.wait_for_timeout(1500)
                            return {
                                "status": "completed",
                                "action_group": group,
                                "label": label,
                                "result_url": page.url,
                                "details": (
                                    f"Executed task action '{label}' from {group} after Galxe wallet dialog handling. "
                                    f"{wallet_dialog_attempt.get('details', '')}".strip()
                                ),
                            }
                        except Exception as retry_exc:
                            exc = retry_exc
                    overlay_attempt = BrowserService._dismiss_transient_overlays(page)
                    if overlay_attempt and overlay_attempt.get("status") == "completed":
                        try:
                            page.get_by_text(label, exact=False).first.click(timeout=5000)
                            page.wait_for_timeout(1500)
                            return {
                                "status": "completed",
                                "action_group": group,
                                "label": label,
                                "result_url": page.url,
                                "details": (
                                    f"Executed task action '{label}' from {group} after overlay dismissal. "
                                    f"{overlay_attempt.get('details', '')}".strip()
                                ),
                            }
                        except Exception as retry_exc:
                            exc = retry_exc
                return {
                    "status": "failed",
                    "action_group": group,
                    "label": label,
                    "result_url": page.url,
                    "details": f"Task action '{label}' from {group} failed: {exc}",
                }
        return {
            "status": "blocked",
            "action_group": "none",
            "label": "",
            "result_url": page.url,
            "details": "No safe follow/join/verify action was available in the parsed quest detail.",
        }

    @staticmethod
    def _discover_galxe_fallback_routes(page_url: str) -> list[str]:
        parsed = urlparse(page_url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        return [
            f"{base}/quest",
            f"{base}/quests",
            f"{base}/explore",
            f"{base}/campaigns",
            "https://app.galxe.com/quest",
            "https://app.galxe.com/quests",
            "https://app.galxe.com/explore",
        ]

    @staticmethod
    def _detect_platform_family(url: str) -> str:
        lowered = url.lower()
        if "galxe" in lowered:
            return "galxe"
        if "taskon" in lowered:
            return "taskon"
        if "zealy" in lowered:
            return "zealy"
        if "layer3" in lowered:
            return "layer3"
        if "coinlist" in lowered:
            return "coinlist"
        if "intract" in lowered:
            return "intract"
        return "generic"

    @staticmethod
    def _should_attempt_platform_quest_cta(platform_family: str, page_url: str) -> bool:
        lowered = page_url.lower()
        if platform_family == "taskon":
            deep_routes = ["/quest/", "/trading-contest", "/home/", "/communities/", "/chainearn/", "/alpha"]
            return not any(route in lowered for route in deep_routes)
        return True

    @staticmethod
    def _normalize_href(base_url: str, href: str) -> str:
        if href.startswith("http://") or href.startswith("https://"):
            return href
        parsed = urlparse(base_url)
        return f"{parsed.scheme}://{parsed.netloc}{href}"

    @staticmethod
    def _build_required_task_steps(required_tasks: list[str], content: str) -> list[dict[str, Any]]:
        lowered = content.lower()
        steps = []
        for task in required_tasks:
            task_lower = task.lower()
            status = "observed" if any(token in lowered for token in task_lower.split()[:3]) else "pending"
            steps.append({"task": task, "status": status})
        return steps

    @staticmethod
    def _build_step_trace(
        *,
        target_url: str,
        content: str,
        title: str,
        candidate_actions: dict[str, list[str]],
        required_tasks: list[str],
        live_mode: bool,
        wallet_profile: dict[str, Any],
        auth_state: dict[str, Any],
        action_attempt: dict[str, Any] | None,
        campaign_selection: dict[str, Any] | None,
        platform_login_attempt: dict[str, Any] | None,
        task_action_attempt: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        trace = [
            {"step": "open_campaign_page", "status": "completed", "details": f"Loaded {target_url}"},
            {"step": "capture_page_context", "status": "completed", "details": f"Captured page title: {title}"},
            {
                "step": "detect_session_state",
                "status": "completed" if auth_state["authenticated"] else "blocked",
                "details": ", ".join(auth_state["signals"]) or "No authenticated session signals detected",
            },
            {
                "step": "discover_wallet_entrypoints",
                "status": "completed" if candidate_actions["wallet_actions"] else "blocked",
                "details": ", ".join(candidate_actions["wallet_actions"]) or "No wallet entrypoint detected on the page",
            },
            {
                "step": "discover_social_tasks",
                "status": "completed" if candidate_actions["social_actions"] else "blocked",
                "details": ", ".join(candidate_actions["social_actions"]) or "No social task CTA detected",
            },
            {
                "step": "discover_proof_submission",
                "status": "completed" if candidate_actions["proof_actions"] else "blocked",
                "details": ", ".join(candidate_actions["proof_actions"]) or "No proof submission UI detected",
            },
        ]
        if live_mode:
            live_status = "ready" if wallet_profile["configured"] else "blocked"
            live_details = (
                "Wallet configured, live quest execution can continue to auth-aware actions."
                if wallet_profile["configured"]
                else "Wallet is not configured, so live wallet connection was not attempted."
            )
            trace.append({"step": "wallet_gate", "status": live_status, "details": live_details})
        else:
            trace.append(
                {
                    "step": "wallet_gate",
                    "status": "skipped",
                    "details": "Quest runner is in dry-run mode. No wallet or account actions were attempted.",
                }
            )
        if action_attempt is not None:
            trace.append(
                {
                    "step": "attempt_safe_quest_cta",
                    "status": action_attempt.get("status", "blocked"),
                    "details": action_attempt.get("details", "No quest CTA attempt was made."),
                }
            )
        if campaign_selection is not None:
            trace.append(
                {
                    "step": "select_campaign_page",
                    "status": campaign_selection.get("status", "blocked"),
                    "details": campaign_selection.get("details", "No campaign page was selected."),
                }
            )
        if platform_login_attempt is not None:
            trace.append(
                {
                    "step": "attempt_platform_login",
                    "status": platform_login_attempt.get("status", "blocked"),
                    "details": platform_login_attempt.get("details", "No platform login action was attempted."),
                }
            )
        if task_action_attempt is not None:
            trace.append(
                {
                    "step": "attempt_task_action",
                    "status": task_action_attempt.get("status", "blocked"),
                    "details": task_action_attempt.get("details", "No task action was attempted."),
                }
            )
        trace.append(
            {
                "step": "map_required_tasks",
                "status": "completed",
                "details": f"Mapped {len(required_tasks)} required tasks against discovered page signals.",
            }
        )
        return trace

    def run_ipo_campaign(
        self,
        campaign_title: str,
        url: str,
        required_tasks: list[str],
        *,
        wallet_address: str = "",
        wallet_label: str = "operator-wallet",
        live_mode: bool = False,
        storage_state_path: str = "",
        user_data_dir: str = "",
    ) -> dict[str, Any]:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        slug = campaign_title.lower().replace("/", "-").replace(" ", "-")[:80]
        screenshot_path = RUNS_DIR / f"{timestamp}-{slug or 'ipo-run'}.png"
        target_url = url if self.is_probably_url(url) else self.resolve_ipo_target_url(primary=url)
        platform_family = self._detect_platform_family(target_url)
        wallet_profile = self.build_wallet_profile(wallet_address, wallet_label)

        action_attempt: dict[str, Any] | None = None
        campaign_selection: dict[str, Any] | None = None
        quest_detail: dict[str, Any] | None = None
        platform_login_attempt: dict[str, Any] | None = None
        task_action_attempt: dict[str, Any] | None = None
        try:
            with sync_playwright() as playwright:
                if user_data_dir:
                    context = playwright.chromium.launch_persistent_context(
                        user_data_dir=user_data_dir,
                        headless=True,
                        viewport={"width": 1440, "height": 980},
                    )
                    browser = None
                else:
                    browser = playwright.chromium.launch(headless=True)
                    context_kwargs: dict[str, Any] = {"viewport": {"width": 1440, "height": 980}}
                    if storage_state_path:
                        context_kwargs["storage_state"] = storage_state_path
                    context = browser.new_context(**context_kwargs)
                page = context.new_page()
                page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(2000)
                title = page.title()
                content = page.locator("body").inner_text()[:3000]
                clickable_labels = self._extract_clickable_labels(page)
                candidate_actions = self._collect_candidate_actions(clickable_labels)
                auth_state = self._detect_auth_state(content, clickable_labels)
                campaign_candidates = self._discover_campaign_links(page)
                if platform_family != "galxe":
                    if live_mode and candidate_actions["quest_actions"] and self._should_attempt_platform_quest_cta(platform_family, page.url):
                        action_attempt = self._attempt_quest_cta(context, page, candidate_actions, live_mode)
                        if action_attempt and action_attempt.get("status") == "completed":
                            active_page = page
                            target_result_url = str(action_attempt.get("result_url", "")) or page.url
                            for candidate_page in list(context.pages):
                                try:
                                    if candidate_page.url == target_result_url:
                                        active_page = candidate_page
                                        break
                                except Exception:
                                    continue
                            active_page.wait_for_timeout(1500)
                            title = active_page.title()
                            content = active_page.locator("body").inner_text()[:3000]
                            clickable_labels = self._extract_clickable_labels(active_page)
                            candidate_actions = self._collect_candidate_actions(clickable_labels)
                            auth_state = self._detect_auth_state(content, clickable_labels)
                            page = active_page
                    quest_detail = self._parse_quest_detail(page)
                    if live_mode:
                        platform_login_attempt = self._attempt_platform_login(page, context, quest_detail, live_mode)
                        if platform_login_attempt and platform_login_attempt.get("status") == "completed":
                            page.wait_for_timeout(1500)
                            title = page.title()
                            content = page.locator("body").inner_text()[:3000]
                            clickable_labels = self._extract_clickable_labels(page)
                            candidate_actions = self._collect_candidate_actions(clickable_labels)
                            quest_detail = self._parse_quest_detail(page)
                            auth_state = self._detect_auth_state(content, clickable_labels)
                        task_action_attempt = self._attempt_task_action(page, quest_detail, live_mode)
                        if task_action_attempt and task_action_attempt.get("status") == "completed":
                            page.wait_for_timeout(1200)
                            title = page.title()
                            content = page.locator("body").inner_text()[:3000]
                            clickable_labels = self._extract_clickable_labels(page)
                            candidate_actions = self._collect_candidate_actions(clickable_labels)
                            quest_detail = self._parse_quest_detail(page)
                            auth_state = self._detect_auth_state(content, clickable_labels)
                    if action_attempt is None:
                        action_attempt = {
                            "status": "completed",
                            "details": f"Opened {platform_family} landing page and inspected registration/task controls.",
                            "clicked_label": "",
                            "result_url": page.url,
                        }
                elif live_mode and auth_state["authenticated"] and candidate_actions["quest_actions"]:
                    first_label = candidate_actions["quest_actions"][0]
                    cta = page.get_by_text(first_label, exact=False).first
                    try:
                        cta.click(timeout=5000)
                        page.wait_for_timeout(1500)
                        action_attempt = {
                            "status": "completed",
                            "details": f"Clicked quest CTA '{first_label}' and reached {page.url}",
                            "clicked_label": first_label,
                            "result_url": page.url,
                        }
                        campaign_candidates = self._discover_campaign_links(page)
                        if campaign_candidates:
                            selected = self._select_campaign_candidate(campaign_candidates) or campaign_candidates[0]
                            selected_url = self._normalize_href(page.url, selected["url"])
                            page.goto(selected_url, wait_until="domcontentloaded", timeout=30000)
                            page.wait_for_timeout(1500)
                            campaign_selection = {
                                "status": "completed",
                                "details": f"Opened campaign '{selected['title']}'",
                                "title": selected["title"],
                                "url": selected_url,
                            }
                            title = page.title()
                            content = page.locator("body").inner_text()[:3000]
                            clickable_labels = self._extract_clickable_labels(page)
                            candidate_actions = self._collect_candidate_actions(clickable_labels)
                            quest_detail = self._parse_quest_detail(page)
                            platform_login_attempt = self._attempt_platform_login(page, context, quest_detail, live_mode)
                            if platform_login_attempt and platform_login_attempt.get("status") == "completed":
                                quest_detail = self._parse_quest_detail(page)
                            task_action_attempt = self._attempt_task_action(page, quest_detail, live_mode)
                            if task_action_attempt and task_action_attempt.get("status") == "completed":
                                quest_detail = self._parse_quest_detail(page)
                        else:
                            fallback_labels = [
                                label
                                for label in candidate_actions["quest_actions"]
                                if label.lower() != first_label.lower()
                            ]
                            for fallback_label in fallback_labels:
                                try:
                                    page.get_by_text(fallback_label, exact=False).first.click(timeout=4000)
                                    page.wait_for_timeout(1500)
                                    campaign_candidates = self._discover_campaign_links(page)
                                    if campaign_candidates:
                                        break
                                except Exception:
                                    continue
                            if not campaign_candidates:
                                for route in self._discover_galxe_fallback_routes(page.url):
                                    try:
                                        page.goto(route, wait_until="domcontentloaded", timeout=15000)
                                        page.wait_for_timeout(1200)
                                        campaign_candidates = self._discover_campaign_links(page)
                                        if campaign_candidates:
                                            break
                                    except Exception:
                                        continue
                            if campaign_candidates:
                                selected = self._select_campaign_candidate(campaign_candidates) or campaign_candidates[0]
                                selected_url = self._normalize_href(page.url, selected["url"])
                                page.goto(selected_url, wait_until="domcontentloaded", timeout=30000)
                                page.wait_for_timeout(1500)
                                campaign_selection = {
                                    "status": "completed",
                                    "details": f"Opened campaign '{selected['title']}' after fallback navigation",
                                    "title": selected["title"],
                                    "url": selected_url,
                                }
                                title = page.title()
                                content = page.locator("body").inner_text()[:3000]
                                clickable_labels = self._extract_clickable_labels(page)
                                candidate_actions = self._collect_candidate_actions(clickable_labels)
                                quest_detail = self._parse_quest_detail(page)
                                platform_login_attempt = self._attempt_platform_login(page, context, quest_detail, live_mode)
                                if platform_login_attempt and platform_login_attempt.get("status") == "completed":
                                    quest_detail = self._parse_quest_detail(page)
                                task_action_attempt = self._attempt_task_action(page, quest_detail, live_mode)
                                if task_action_attempt and task_action_attempt.get("status") == "completed":
                                    quest_detail = self._parse_quest_detail(page)
                            else:
                                campaign_selection = {
                                    "status": "blocked",
                                    "details": "No campaign links were discovered after quest app open and fallback navigation.",
                                }
                    except Exception as exc:
                        action_attempt = {
                            "status": "failed",
                            "details": f"Could not click quest CTA '{first_label}': {exc}",
                            "clicked_label": first_label,
                            "result_url": page.url,
                        }
                        campaign_selection = {
                            "status": "blocked",
                            "details": "Campaign discovery was skipped because the quest CTA click failed.",
                        }
                elif live_mode:
                    action_attempt = {
                        "status": "blocked",
                        "details": "Live mode enabled, but no authenticated quest CTA was safe to execute.",
                    }
                    campaign_candidates = self._discover_campaign_links(page)
                page.screenshot(path=str(screenshot_path), full_page=True)
                context.close()
                if browser is not None:
                    browser.close()
        except Exception as exc:
            return {
                "runner_status": "failed",
                "mode": "live" if live_mode else "dry_run",
                "url": target_url,
                "page_title": "",
                "content_preview": "",
                "screenshot_path": "",
                "observed_signals": [],
                "wallet_profile": wallet_profile,
                "step_trace": [],
                "candidate_actions": {
                    "wallet_actions": [],
                    "social_actions": [],
                    "proof_actions": [],
                    "quest_actions": [],
                },
                "auth_state": {"authenticated": False, "signals": []},
                "action_attempt": None,
                "campaign_candidates": [],
                "campaign_selection": None,
                "quest_detail": None,
                "platform_login_attempt": None,
                "task_action_attempt": None,
                "user_data_dir_loaded": bool(user_data_dir),
                "error": str(exc),
            }

        lowered = content.lower()
        observed_signals = [
            {"task": task, "observed": task.lower()[:24] in lowered}
            for task in required_tasks
        ]
        required_task_steps = self._build_required_task_steps(required_tasks, content)
        step_trace = self._build_step_trace(
            target_url=target_url,
            content=content,
            title=title,
            candidate_actions=candidate_actions,
            required_tasks=required_tasks,
            live_mode=live_mode,
            wallet_profile=wallet_profile,
            auth_state=auth_state,
            action_attempt=action_attempt,
            campaign_selection=campaign_selection,
            platform_login_attempt=platform_login_attempt,
            task_action_attempt=task_action_attempt,
        )

        return {
            "runner_status": "completed",
            "mode": "live" if live_mode else "dry_run",
            "url": target_url,
            "page_title": title,
            "content_preview": content,
            "screenshot_path": str(screenshot_path),
            "observed_signals": observed_signals,
            "wallet_profile": wallet_profile,
            "storage_state_loaded": bool(storage_state_path),
            "user_data_dir_loaded": bool(user_data_dir),
            "auth_state": auth_state,
            "candidate_actions": candidate_actions,
            "campaign_candidates": campaign_candidates,
            "required_task_steps": required_task_steps,
            "action_attempt": action_attempt,
            "campaign_selection": campaign_selection,
            "quest_detail": quest_detail,
            "platform_login_attempt": platform_login_attempt,
            "task_action_attempt": task_action_attempt,
            "step_trace": step_trace,
            "platform_family": platform_family,
        }
