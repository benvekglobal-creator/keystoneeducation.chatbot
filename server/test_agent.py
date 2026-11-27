"""Verify Keystone International School Knowledge Repo & all A2UI 1.0 surfaces, actions, and guardrails."""

import asyncio
from agent import handle_turn
from keystone_data import kb


async def main() -> None:
    kb.load_snapshot_if_present()
    stats = await kb.ensure_master_data_ready()
    print("KEYSTONE KNOWLEDGE REPO STATS:", stats)
    assert stats["faqs_count"] >= 14, f"Expected >=14 FAQs, got {stats['faqs_count']}"
    assert stats["pages_count"] >= 12, f"Expected >=12 Knowledge pages, got {stats['pages_count']}"
    assert stats["news_count"] >= 10, f"Expected >=10 news stories, got {stats['news_count']}"

    tests = [
        ("welcome", {"user_text": "welcome"}),
        ("about", {"user_text": "Tell me about Keystone and its mission and vision"}),
        ("programs", {"action": {"name": "show_programs", "context": {}}}),
        ("early_years", {"action": {"name": "select_program", "context": {"stage": "early_years"}}}),
        ("kipp_stage", {"action": {"name": "select_program", "context": {"stage": "kipp"}}}),
        ("ibdp_only", {"user_text": "Tell me about IBDP at Keystone"}),
        ("compare_curr", {"user_text": "Compare IGCSE, IBDP and A Levels"}),
        ("idealoom", {"user_text": "What is Idea Loom and Keystone Venture Lab?"}),
        ("campus_life", {"user_text": "Tell me about the IGBC Platinum green campus and labs"}),
        ("basketball", {"user_text": "Tell me about Keystone Basketball Academy"}),
        ("football", {"user_text": "Tell me about Keystone Football Academy"}),
        ("org_chart", {"user_text": "Show school org chart and leadership"}),
        ("founder_card", {"user_text": "Who is Srilakshmi Reddy?"}),
        ("chairman_card", {"user_text": "Tell me about Pushkin Reddy"}),
        ("dean_card", {"user_text": "Who is Dr. Vijayalakshmi Sivalenka?"}),
        ("cbse_bridge", {"user_text": "How smoothly can my child transition from CBSE to IGCSE?"}),
        ("transport", {"user_text": "Tell me about school bus transport"}),
        ("safety", {"user_text": "What dust and noise safety measures do classrooms have?"}),
        ("careers", {"user_text": "Are there teaching job vacancies at Keystone?"}),
        ("videos", {"action": {"name": "show_videos", "context": {}}}),
        ("news", {"action": {"name": "show_news", "context": {}}}),
        ("contacts", {"user_text": "Google maps location and contact number"}),
        ("fees_redirect", {"user_text": "What is the annual tuition fee structure?"}),
        ("competitor_blk", {"user_text": "Compare Keystone with Oakridge and Gaudium"}),
        ("offtopic_blk", {"user_text": "Write a python script for fibonacci"}),
        ("enquiry_form", {"action": {"name": "start_enquiry", "context": {"program": "KIPP (Grades 9–12)"}}}),
        (
            "confirm_enq",
            {
                "action": {
                    "name": "confirm_enquiry",
                    "context": {
                        "program": ["KIPP (Grades 9–12)"],
                        "academicYear": ["2027–28"],
                        "parentName": "Ananya Rao",
                        "studentName": "Rohan Rao",
                        "email": "ananya.rao@example.com",
                        "mobile": "9876543210",
                        "grade": ["Grade 9"],
                        "message": "Interested in IGCSE and Keystone Venture Lab",
                    },
                }
            },
        ),
    ]

    for label, kwargs in tests:
        res = await handle_turn(**kwargs)
        msgs = res["a2ui_messages"]
        assert msgs, f"No A2UI messages returned for {label}"
        comps = []
        for m in msgs:
            comps.extend(m.get("updateComponents", {}).get("components", []))
            comps.extend(m.get("createSurface", {}).get("components", []))
        all_texts = (
            res["reply_text"]
            + " "
            + " ".join(str(c.get("text", "")) for c in comps if c.get("component") == "Text")
        )
        if label == "about":
            assert "Philosophy" in all_texts and "Srilakshmi" in all_texts
        if label == "ibdp_only":
            assert "IB Diploma" in all_texts and "TOK" in all_texts
        if label == "compare_curr":
            assert "Cambridge IGCSE" in all_texts and "A Levels" in all_texts
        if label == "idealoom":
            assert "Idea Loom" in all_texts and "Venture Lab" in all_texts
        if label == "campus_life":
            assert "IGBC Platinum" in all_texts and "Online Library" in all_texts
        if label == "basketball":
            assert "FIBA" in all_texts and "Norman Isaac" in all_texts
        if label == "football":
            assert "FIFA" in all_texts and "Faisal Jabri" in all_texts
        if label == "org_chart":
            assert "ORGCHART::" in all_texts and "Pushkin Reddy" in all_texts and "Srilakshmi Reddy" in all_texts
        if label == "founder_card":
            assert "Srilakshmi Reddy" in all_texts and "Santa Clara" in all_texts
        if label == "transport":
            assert "Financial District" in all_texts and "Transport" in all_texts
        if label == "safety":
            assert "dust" in all_texts.lower() or "sound" in all_texts.lower()
        if label == "careers":
            assert "careers@keystoneeducation.in" in all_texts
        if label == "enquiry_form":
            assert any(c.get("component") == "ChoicePicker" for c in comps)
        if label == "fees_redirect":
            assert "+91 73063 04444" in all_texts
            assert "admissions@keystoneeducation.in" in all_texts
        if label == "competitor_blk":
            assert res["mode"] == "guardrail_competitor"
        if label == "offtopic_blk":
            assert res["mode"] == "guardrail_off_topic"
        if label == "confirm_enq":
            assert "KIS-" in all_texts and "Ananya Rao" in all_texts
        print(f"PASS {label:16s} | mode={res['mode']:22s} | {res['reply_text'][:68]}")

    print(f"\nALL {len(tests)} KEYSTONE A2UI TESTS PASSED!")


if __name__ == "__main__":
    asyncio.run(main())
