# ─────────────────────────────────────────────
#  WITH HARNESS  —  the same model, in a loop
# ─────────────────────────────────────────────

code = ask_model(TASK)                 # model's first attempt

for step in range(MAX_STEPS):
    passed, error = run(code)          # VERIFY  run it, see the truth
    if passed:
        break                          #         done — tests pass

    code = ask_model(code, error)      # ACT     model fixes it using the error
                                       # GATHER  loop back, run again

#  The model didn't get smarter.
#  The HARNESS gave it the missing piece: feedback.
