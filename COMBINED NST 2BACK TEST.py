from psychopy import visual, core, event, gui
import random, string, csv, os, datetime

# ============================================================
# COMBINED TASK: 2-BACK (self-referential vs control) + NST
# - ONE run = ONE participant CSV
# - Folder structure: data/control/ and data/manipulation/
# - 2-BACK first, then NST
# - 2-BACK keys: 4/8 (block2 switches mapping)
# - 2-BACK: 30% targets in EVERY block (both conditions)
# - Manipulation condition: on NON-target trials, 70% of letters drawn from participant name
# - NST: practice w/ feedback until PERFECT, then 40 sequences (10 per effort: 20/40/60/80), NO feedback
# ============================================================

# ===============================
# PARTICIPANT INFO (name only)
# ===============================
dlg = gui.Dlg(title="Participant Information")
dlg.addField("Enter your FIRST name (same as Qualtrics):")
dlg.show()
if not dlg.OK:
    core.quit()

participant_id = (dlg.data[0] or "").strip().upper() or "NAME"
name_letters = [c for c in participant_id if c.isalpha()]
if len(name_letters) == 0:
    name_letters = list("NAME")

# ===============================
# ASSIGN CONDITION (random each run)
# ===============================
condition = random.choice(["control", "manipulation"])

# ===============================
# WINDOW + STIM
# ===============================
win = visual.Window(size=(900, 700), color="black", units="height")

big_stim     = visual.TextStim(win, height=0.22, color="white")
rule_text    = visual.TextStim(win, pos=(0, 0.35), height=0.055, color="white")
timer_text   = visual.TextStim(win, pos=(0, -0.40), height=0.05, color="white")
main_text    = visual.TextStim(win, height=0.06, wrapWidth=1.2, color="white")

# ===============================
# DATA FOLDER + FILE
# ===============================
base_folder = "data"
group_folder = os.path.join(base_folder, condition)
os.makedirs(group_folder, exist_ok=True)

timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
filename = os.path.join(group_folder, f"COMBINED_{participant_id}_{condition}_{timestamp}.csv")

dataFile = open(filename, "w", newline="")
writer = csv.writer(dataFile)

HEADER = [
    "participant_id","condition","task","block","trial",
    "stimulus","trial_type","correct_response","response",
    "accuracy","rt_ms","switch","n_back_match",
    "sequence_id","sequence_pos","effort_level","target_switches",
    "sequence_rt_ms","sequence_errors","sequence_correct","sequence_timed_out"
]
writer.writerow(HEADER)

# ============================================================
# ----------------------- 2-BACK TASK ------------------------
# ============================================================
alphabet = list(string.ascii_uppercase)

def generate_2back_letter(previous_letters, target_probability=0.30):
    """
    Returns (letter, n_back_match)
    n_back_match: 1 if current == two-back, else 0
    Target rate ~ 30% for trials where len(previous_letters) >= 2.

    IMPORTANT:
    - Targets always equal the 2-back letter.
    - Non-targets must NOT equal the 2-back letter.
    - In manipulation condition, on NON-target trials only,
      70% of letters drawn from participant name letters.
    """
    if len(previous_letters) < 2:
        return random.choice(alphabet), 0

    is_target = (random.random() < target_probability)

    if is_target:
        return previous_letters[-2], 1

    # Non-target: must differ from 2-back letter
    two_back = previous_letters[-2]
    while True:
        if condition == "manipulation" and random.random() < 0.70:
            letter = random.choice(name_letters)
        else:
            letter = random.choice(alphabet)
        if letter != two_back:
            return letter, 0

def run_2back_block(duration_sec, block_name, match_key_block, nonmatch_key_block):
    """
    Self-paced after 2 warmup letters:
    - First 2 trials: auto-display 1s each, no response captured
    - From trial 3 onward: waits for a keypress (4/8) unless block time expires
    - Shows feedback (green/red) on response trials
    - Key mapping is passed in so block 2 can switch rules
    """
    task = "2BACK"
    block_clock = core.Clock()
    trial_clock = core.Clock()
    previous_letters = []
    trial = 0

    while block_clock.getTime() < duration_sec:
        trial += 1
        letter, n_back_match = generate_2back_letter(previous_letters)

        big_stim.color = "white"
        big_stim.text = letter

        # Rule display for THIS block
        rule_text.text = f"{match_key_block} = MATCH         {nonmatch_key_block} = NOT MATCH"

        remaining = max(0, duration_sec - block_clock.getTime())
        mins = int(remaining // 60)
        secs = int(remaining % 60)
        timer_text.text = f"Time Remaining: {mins:02d}:{secs:02d}"

        # ---- first two letters: no response ----
        if trial <= 2:
            big_stim.draw(); rule_text.draw(); timer_text.draw()
            win.flip()
            core.wait(1.0)

            previous_letters.append(letter)

            writer.writerow([
                participant_id, condition, task, block_name, trial,
                letter,
                "target" if n_back_match == 1 else "nontarget",
                "", "", 0, 0,
                "", n_back_match,
                block_name, trial,
                "", "",
                "", "", "", 0
            ])
            continue

        # ---- response trials ----
        event.clearEvents(eventType="keyboard")
        trial_clock.reset()

        correct_key = match_key_block if n_back_match == 1 else nonmatch_key_block
        trial_type = "target" if n_back_match == 1 else "nontarget"

        responded = False
        response = ""
        rt_ms = 0.0
        accuracy = 0
        timed_out = 0

        while not responded:
            remaining = max(0, duration_sec - block_clock.getTime())
            mins = int(remaining // 60)
            secs = int(remaining % 60)
            timer_text.text = f"Time Remaining: {mins:02d}:{secs:02d}"

            big_stim.draw(); rule_text.draw(); timer_text.draw()
            win.flip()

            keys = event.getKeys(keyList=[match_key_block, nonmatch_key_block, "escape"], timeStamped=trial_clock)
            if keys:
                k, t = keys[0]
                if k == "escape":
                    dataFile.close()
                    win.close()
                    core.quit()

                response = k
                rt_ms = max(0.0, t * 1000.0)
                accuracy = 1 if response == correct_key else 0
                responded = True

                # feedback
                big_stim.color = "green" if accuracy == 1 else "red"
                big_stim.draw(); rule_text.draw(); timer_text.draw()
                win.flip()
                core.wait(0.5)

            # if block ends mid-trial
            if remaining <= 0:
                timed_out = 1
                response = ""
                rt_ms = 0.0
                accuracy = 0
                responded = True
                break

        writer.writerow([
            participant_id, condition, task, block_name, trial,
            letter, trial_type, correct_key, response,
            accuracy, round(rt_ms, 2),
            "", n_back_match,
            block_name, trial,
            "", "",
            "", "", "", timed_out
        ])

        previous_letters.append(letter)

# ---------------- 2-BACK INSTRUCTIONS + RUN ----------------
main_text.text = (
    "2-Back Task\n\n"
    "You will see letters one at a time.\n\n"
    "If the letter MATCHES the one shown TWO letters ago:\n"
    "press the MATCH key.\n\n"
    "If it does NOT match:\n"
    "press the NOT MATCH key.\n\n"
    "The first TWO letters will appear automatically.\n"
    "Start responding on the THIRD letter.\n\n"
    "Press SPACE to begin."
)
main_text.draw(); win.flip()
event.waitKeys(keyList=["space"])

# Practice (1 min): 4=match, 8=not match
main_text.text = (
    "2-Back Practice (1 minute)\n\n"
    "4 = MATCH\n"
    "8 = NOT MATCH\n\n"
    "Press SPACE to begin."
)
main_text.draw(); win.flip()
event.waitKeys(keyList=["space"])
run_2back_block(60, "practice", match_key_block="4", nonmatch_key_block="8")

# Block 1 (5 min): 4=match, 8=not match
main_text.text = (
    "2-Back Block 1 (5 minutes)\n\n"
    "4 = MATCH\n"
    "8 = NOT MATCH\n\n"
    "Press SPACE to begin."
)
main_text.draw(); win.flip()
event.waitKeys(keyList=["space"])
run_2back_block(300, "block1", match_key_block="4", nonmatch_key_block="8")

# Block 2 (5 min): SWITCHED mapping
main_text.text = (
    "2-Back Block 2 (5 minutes)\n\n"
    "Rules have switched:\n"
    "4 = NOT MATCH\n"
    "8 = MATCH\n\n"
    "Press SPACE to begin."
)
main_text.draw(); win.flip()
event.waitKeys(keyList=["space"])
run_2back_block(300, "block2", match_key_block="8", nonmatch_key_block="4")

# Transition screen to NST
main_text.text = (
    "Great job.\n\n"
    "You will now complete a second task.\n\n"
    "Press SPACE to continue."
)
main_text.draw(); win.flip()
event.waitKeys(keyList=["space"])


# ============================================================
# ----------------------- NST TASK ---------------------------
# ============================================================
task = "NST"
even_key = "f"
odd_key = "j"
digits = list(range(1, 10))
trial_clock = core.Clock()

def is_odd(n: int) -> bool:
    return (n % 2) == 1

def correct_key_for_digit(n: int) -> str:
    return odd_key if is_odd(n) else even_key

def count_parity_switches(seq):
    switches = 0
    for i in range(1, len(seq)):
        if is_odd(seq[i]) != is_odd(seq[i-1]):
            switches += 1
    return switches

def effort_to_switch_range(effort_level):
    # 20% -> 1–2 switches, 40% -> 3–4, 60% -> 5–6, 80% -> 7–8
    if effort_level == 20: return (1, 2)
    if effort_level == 40: return (3, 4)
    if effort_level == 60: return (5, 6)
    if effort_level == 80: return (7, 8)
    raise ValueError("effort_level must be one of: 20, 40, 60, 80")

def make_sequence_with_switches(target_switches, max_tries=10000):
    for _ in range(max_tries):
        seq = digits.copy()
        random.shuffle(seq)
        if count_parity_switches(seq) == target_switches:
            return seq

    best_seq = None
    best_diff = 999
    for _ in range(3000):
        seq = digits.copy()
        random.shuffle(seq)
        diff = abs(count_parity_switches(seq) - target_switches)
        if diff < best_diff:
            best_diff = diff
            best_seq = seq
            if diff == 0:
                break
    return best_seq

def run_one_sequence(seq, block_name, trial_idx, effort_level, target_switches, feedback_each_digit):
    sequence_id = f"{block_name}_{trial_idx}"
    seq_clock = core.Clock()

    errors = 0
    per_digit_rows = []
    prev_parity = None

    for pos, d in enumerate(seq, start=1):
        curr_parity = is_odd(d)
        is_switch = 0
        if prev_parity is not None and curr_parity != prev_parity:
            is_switch = 1

        correct_response = correct_key_for_digit(d)

        big_stim.color = "white"
        big_stim.text = str(d)
        rule_text.text = "F = EVEN        J = ODD"
        timer_text.text = ""  # no timers in NST

        event.clearEvents(eventType="keyboard")
        trial_clock.reset()

        response = ""
        rt_ms = 0.0
        acc = 0

        while True:
            big_stim.draw()
            rule_text.draw()
            win.flip()

            keys = event.getKeys(keyList=[even_key, odd_key, "escape"], timeStamped=trial_clock)
            if keys:
                k, t = keys[0]
                if k == "escape":
                    dataFile.close()
                    win.close()
                    core.quit()

                response = k
                rt_ms = max(0.0, t * 1000.0)
                acc = 1 if response == correct_response else 0
                if acc == 0:
                    errors += 1
                break

        if feedback_each_digit:
            big_stim.color = "green" if acc == 1 else "red"
            big_stim.draw()
            rule_text.draw()
            win.flip()
            core.wait(0.25)

        per_digit_rows.append({
            "trial": trial_idx,
            "stimulus": d,
            "trial_type": f"{effort_level}%",
            "correct_response": correct_response,
            "response": response,
            "accuracy": acc,
            "rt_ms": rt_ms,
            "switch": is_switch,
            "sequence_id": sequence_id,
            "sequence_pos": pos,
            "effort_level": effort_level,
            "target_switches": target_switches
        })

        prev_parity = curr_parity

    sequence_rt_ms = round(seq_clock.getTime() * 1000.0, 2)

    if block_name == "practice":
        sequence_correct = 1 if errors == 0 else 0
    else:
        sequence_correct = 1 if errors <= 1 else 0

    sequence_timed_out = 0

    for row in per_digit_rows:
        writer.writerow([
            participant_id, condition, task, block_name, row["trial"],
            row["stimulus"], row["trial_type"], row["correct_response"], row["response"],
            row["accuracy"], round(row["rt_ms"], 2), row["switch"], 0,
            row["sequence_id"], row["sequence_pos"], row["effort_level"], row["target_switches"],
            sequence_rt_ms, errors, sequence_correct, sequence_timed_out
        ])

    return sequence_correct, errors, sequence_rt_ms

# ---------------- NST INSTRUCTIONS + PRACTICE ----------------
main_text.text = (
    "Number Switching Task (NST)\n\n"
    "Press F for EVEN numbers\n"
    "Press J for ODD numbers\n\n"
    "Practice will repeat until you complete a full 1–9 sequence perfectly.\n"
    "You will get green/red feedback on every number during practice.\n\n"
    "Press SPACE to begin practice."
)
main_text.draw(); win.flip()
event.waitKeys(keyList=["space"])

practice_trial = 0
while True:
    practice_trial += 1

    seq = make_sequence_with_switches(target_switches=1)

    seq_correct, errors, _ = run_one_sequence(
        seq=seq,
        block_name="practice",
        trial_idx=practice_trial,
        effort_level=20,
        target_switches=1,
        feedback_each_digit=True
    )

    if seq_correct == 1:
        main_text.text = "Perfect! Practice complete.\n\nPress SPACE to start the main task."
        main_text.draw(); win.flip()
        event.waitKeys(keyList=["space"])
        break
    else:
        main_text.text = (
            "Not quite perfect yet.\n\n"
            "Let’s try another practice sequence.\n\n"
            "Press SPACE to continue."
        )
        main_text.draw(); win.flip()
        event.waitKeys(keyList=["space"])

# ---------------- NST MAIN: 40 sequences, balanced effort, NO feedback ----------------
main_text.text = (
    "Main Task\n\n"
    "You will NOT receive color feedback during the main task.\n"
    "Respond to each number as quickly and accurately as you can.\n\n"
    "Press SPACE to begin."
)
main_text.draw(); win.flip()
event.waitKeys(keyList=["space"])

effort_list = [20]*10 + [40]*10 + [60]*10 + [80]*10
random.shuffle(effort_list)

for trial_idx, effort_level in enumerate(effort_list, start=1):
    lo, hi = effort_to_switch_range(effort_level)
    target_switches = random.choice([lo, hi])
    seq = make_sequence_with_switches(target_switches=target_switches)

    run_one_sequence(
        seq=seq,
        block_name="main",
        trial_idx=trial_idx,
        effort_level=effort_level,
        target_switches=target_switches,
        feedback_each_digit=False
    )

# ===============================
# END
# ===============================
main_text.text = "Task Complete.\n\nThank you!"
main_text.draw(); win.flip()
event.waitKeys()

dataFile.close()
win.close()
core.quit()

