"""Import page: choose photos from Google Photos. The Privacy agent checks them automatically.

Only a human can reach this page's actions. The Portfolio agent has no import tool
and cannot change a privacy decision. A decision by hand always wins.
"""

from __future__ import annotations

import html

import streamlit as st

from importers import google_photos as gp
from importers.photo_import import ID_PREFIX, import_session
from sandbox import SandboxError
from security import check_description, check_publication_eligibility, check_title
from ui.common import get_services

CATEGORIES = ["people", "event", "interior", "restaurant"]


def _setup_help() -> None:
    st.info("Google Photos is not set up on this PC yet.")
    st.markdown(
        "1. In the [Google Cloud console](https://console.cloud.google.com/), create a project and enable the "
        "**Google Photos Picker API**.\n"
        "2. In **Google Auth Platform**, keep the app in *Testing* and add your own address as a test user.\n"
        "3. Create an OAuth client of type **Desktop app** and download its JSON file.\n"
        "4. Save that file as:")
    st.code(str(gp.client_secret_path()), language=None)


def _sign_in() -> None:
    """Works on a phone: Google opens in the browser in use, and the user pastes one address back."""
    if "gp_auth_url" not in st.session_state:
        if st.button("Sign in with Google", type="primary"):
            st.session_state["gp_auth_url"] = gp.begin_paste_sign_in()
            st.rerun()
    else:
        st.markdown("1. Open Google and choose your account.\n"
                    "2. After you allow access, the last page **will not load** (it starts with `http://localhost:8765`). "
                    "That is expected.\n"
                    "3. Copy the **whole address** of that page and paste it here. It works once, for 10 minutes. "
                    "Never send it to anyone.")
        st.link_button("Open Google", st.session_state["gp_auth_url"], icon=":material/open_in_new:")
        with st.form("gp_paste", clear_on_submit=True):
            address = st.text_input("Address of the page that did not load", type="password")
            if st.form_submit_button("Finish sign-in", type="primary"):
                try:
                    gp.finish_paste_sign_in(address)
                except gp.GooglePhotosError as exc:
                    if exc.code != "bad_address":
                        st.session_state.pop("gp_auth_url", None)
                    st.error(exc.message)
                else:
                    st.session_state.pop("gp_auth_url", None)
                    st.rerun()
        if st.button("Cancel sign-in"):
            st.session_state.pop("gp_auth_url", None)
            st.rerun()
    with st.expander("I am sitting at the PC"):
        st.caption("Opens Google in this PC's own browser. Nothing to paste.")
        if st.button("Sign in on this PC"):
            with st.spinner("Waiting for Google (3 minutes at most)"):
                gp.sign_in()
            st.rerun()


def _choose(creds) -> None:
    client = gp.PickerClient(creds)
    session = st.session_state.get("gp_session")
    if session is None:
        if st.button("Choose photos", type="primary", icon=":material/add_photo_alternate:"):
            st.session_state["gp_session"] = client.create_session()
            st.rerun()
        return
    st.write(f"Choose up to {gp.MAX_ITEMS} photos on Google's page, press Done there, then come back here.")
    c1, c2, c3 = st.columns(3)
    c1.link_button("Open Google Photos", session["picker_uri"], icon=":material/open_in_new:", width="stretch")
    if c2.button("Import my selection", type="primary", width="stretch"):
        if not client.is_done(session["id"]):
            st.warning("Google has not received your selection yet. Press Done on Google's page first.")
        else:
            with st.spinner("Copying your photos into the sandbox"):
                result = import_session(client, get_services().sandbox, session["id"])
            st.session_state.pop("gp_session", None)
            _review_now()
            st.success(f"{len(result['added'])} added, {len(result['existing'])} already there, "
                       f"{len(result['failed'])} skipped.")
            for message in sorted(set(result["failed"])):
                st.caption(message)
    if c3.button("Start over", width="stretch"):
        client.delete_session(session["id"])
        st.session_state.pop("gp_session", None)
        st.rerun()


def _review_now() -> None:
    privacy = get_services().privacy
    if privacy is None or not privacy.tools.pending():
        return
    with st.status("The Privacy agent is looking at your photos (about 15 seconds each)", expanded=True) as box:
        outcome = privacy.review(lambda e: box.write(f"{e['photo_id']}: {e['verdict']}"))
        box.update(label=outcome["error"] or f"{outcome['reviewed']} photo(s) checked",
                   state="error" if outcome["error"] else "complete")


def _photo_card(photo: dict) -> None:
    pid = photo["photo_id"]
    sb = get_services().sandbox
    left, right = st.columns([1, 2])
    left.image(str(sb.image_path(pid)), width="stretch")
    review = photo.get("privacy_review")
    with right:
        st.markdown(f'<div class="lp-title">{html.escape(photo["title"])}</div>'
                    f'<div class="lp-muted">{html.escape(photo.get("description") or "")}</div>',
                    unsafe_allow_html=True)
        by = "by the Privacy agent" if review and photo.get("override") == "auto" else "by hand"
        if check_publication_eligibility(photo).allowed:
            st.success(f"Can be used (decided {by}).")
        elif photo.get("override") == "manual":
            st.warning("Kept private (decided by hand).")
        elif review:
            st.warning("Kept private by the Privacy agent: " + ", ".join(r.replace("_", " ") for r in review["reasons"]) + ".")
        else:
            st.info("Not checked yet. It stays private until the Privacy agent looks at it.")
        with st.expander("Change by hand (optional)"):
            _rights_form(photo)
            if st.button("Let the agent decide again", key=f"auto_{pid}"):
                sb.reset_review(pid)
                st.rerun()


def _rights_form(photo: dict) -> None:
    pid = photo["photo_id"]
    sb = get_services().sandbox
    with st.form(f"rights_{pid}"):
        title = st.text_input("Title", value=photo["title"], max_chars=80)
        description = st.text_area("Description", value=photo.get("description", ""), max_chars=600)
        category = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(photo["category"]))
        allow = st.toggle("May be published", value=check_publication_eligibility(photo).allowed)
        sure = st.checkbox("I confirm that I may publish this photo and that everyone visible agrees.")
        if st.form_submit_button("Save"):
            problems = check_title(title) + check_description(description)
            if allow and not sure:
                problems.append("tick the confirmation before opening a photo to publication")
            if problems:
                st.error("Not saved: " + "; ".join(problems) + ".")
                return
            sb.update_imported_photo(pid, title=title.strip(), category=category, description=description.strip(),
                                     visibility="public" if allow else "private",
                                     client_consent="granted" if allow else "denied")
            st.rerun()


def render() -> None:
    st.title("Import photos")
    st.markdown('<p class="lp-lede">Choose photos from your own Google Photos. They are copied into the local '
                "sandbox without location data, and the Privacy agent decides which ones can be used.</p>",
                unsafe_allow_html=True)
    try:
        if not gp.client_secret_path().is_file():
            _setup_help()
        else:
            creds = gp.load_credentials()
            if creds is None:
                _sign_in()
            else:
                _choose(creds)
                if st.button("Disconnect Google", icon=":material/logout:"):
                    gp.sign_out()
                    st.session_state.pop("gp_session", None)
                    st.rerun()
    except (gp.GooglePhotosError, SandboxError) as exc:
        st.error(exc.message)

    imported = [p for p in get_services().sandbox.catalog() if p["photo_id"].startswith(ID_PREFIX)]
    st.subheader("Imported photos")
    if not imported:
        st.caption("Nothing imported yet.")
    else:
        usable = sum(check_publication_eligibility(p).allowed for p in imported)
        st.write(f"The agent can use **{usable} of {len(imported)}** photos.")
        if any(not p.get("privacy_review") and p.get("override", "auto") == "auto" for p in imported):
            if st.button("Check the new photos now", icon=":material/visibility:"):
                _review_now()
                st.rerun()
    for photo in imported:
        _photo_card(photo)
