# ─────────────────────────────────────────────
#  NO HARNESS  —  just a model
# ─────────────────────────────────────────────

reply = ask_model(TASK)        # 1. model writes code
code  = extract_func(reply)    # 2. we take it
save(code)                     # 3. we keep it

#  …and that's it.
#
#  Nobody runs the code.
#  The model never sees it fail.
#  A wrong answer ships — silently.
