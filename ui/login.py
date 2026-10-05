import tkinter as tk
from tkinter import messagebox
import os
import sys

# ============================================================
# AURA — INTELLIGENT SAFETY SYSTEM
# Professional Login Interface
# ============================================================

# ------------------------------------------------------------
# COLORS
# ------------------------------------------------------------
BROWN = "#6B321D"
DARK_BROWN = "#35170E"
BLACK = "#171717"
WHITE = "#FFFFFF"
OFF_WHITE = "#FAF8F5"
LIGHT_GREY = "#E6E2DE"
MID_GREY = "#77716D"
PLACEHOLDER = "#A7A3A0"
BORDER = "#D5D0CB"
GREEN = "#38A169"


# ------------------------------------------------------------
# TRY TO IMPORT YOUR EXISTING AUTHENTICATION
# ------------------------------------------------------------
try:
    from auth import authenticate_user
except ImportError:
    authenticate_user = None


# ------------------------------------------------------------
# MAIN WINDOW
# ------------------------------------------------------------
root = tk.Tk()
root.title("AURA — Intelligent Safety System")

# Large professional application window
screen_w = root.winfo_screenwidth()
screen_h = root.winfo_screenheight()

window_w = min(1500, screen_w - 80)
window_h = min(900, screen_h - 100)

x = (screen_w - window_w) // 2
y = (screen_h - window_h) // 2

root.geometry(f"{window_w}x{window_h}+{x}+{y}")
root.minsize(1100, 700)
root.configure(bg=WHITE)


# ============================================================
# MAIN BACKGROUND
# ============================================================

main = tk.Frame(root, bg=WHITE)
main.pack(fill="both", expand=True)


# ============================================================
# LEFT SIDE — AURA BRANDING
# ============================================================

left = tk.Frame(
    main,
    bg=WHITE,
    width=int(window_w * 0.57)
)

left.pack(
    side="left",
    fill="both",
    expand=True
)

left.pack_propagate(False)


# ------------------------------------------------------------
# Decorative subtle curves
# ------------------------------------------------------------

decor = tk.Canvas(
    left,
    bg=WHITE,
    highlightthickness=0
)

decor.place(
    relx=0,
    rely=0,
    relwidth=1,
    relheight=1
)

# very subtle background curves
for i in range(7):
    offset = i * 18
    decor.create_arc(
        -180 - offset,
        -130 - offset,
        260 + offset,
        310 + offset,
        start=20,
        extent=95,
        style="arc",
        outline="#F1E9E4",
        width=1
    )

for i in range(5):
    offset = i * 18
    decor.create_arc(
        -220 - offset,
        window_h - 240 - offset,
        280 + offset,
        window_h + 260 + offset,
        start=265,
        extent=90,
        style="arc",
        outline="#F3ECE8",
        width=1
    )


# ============================================================
# LEFT CONTENT
# ============================================================

brand = tk.Frame(
    left,
    bg=WHITE
)

brand.place(
    relx=0.12,
    rely=0.075,
    relwidth=0.78,
    relheight=0.86
)


# ============================================================
# AURA LOGO — VECTOR STYLE
# ============================================================

logo_canvas = tk.Canvas(
    brand,
    width=230,
    height=150,
    bg=WHITE,
    highlightthickness=0
)

logo_canvas.pack(
    anchor="w",
    pady=(0, 0)
)


# Large stylized A
# Left side
logo_canvas.create_polygon(
    30, 120,
    72, 25,
    105, 25,
    142, 120,
    116, 120,
    90, 58,
    58, 120,
    fill=BROWN,
    outline=""
)

# Right angled A section
logo_canvas.create_polygon(
    104, 25,
    145, 120,
    178, 120,
    137, 25,
    fill=DARK_BROWN,
    outline=""
)

# Eye / AI centre
logo_canvas.create_oval(
    75, 57,
    119, 101,
    fill=WHITE,
    outline=BROWN,
    width=4
)

logo_canvas.create_oval(
    86, 68,
    108, 90,
    fill=DARK_BROWN,
    outline=""
)

logo_canvas.create_oval(
    93, 72,
    100, 79,
    fill=WHITE,
    outline=""
)


# ============================================================
# AURA WORDMARK
# ============================================================

aura = tk.Label(
    brand,
    text="AURA",
    font=("Helvetica", 62, "bold"),
    fg=BROWN,
    bg=WHITE
)

aura.pack(
    anchor="w",
    pady=(0, 2)
)


# underline
underline = tk.Frame(
    brand,
    bg=BROWN,
    height=3,
    width=110
)

underline.pack(
    anchor="w",
    pady=(0, 8)
)


# Intelligent Safety System
system_name = tk.Label(
    brand,
    text="I N T E L L I G E N T   S A F E T Y   S Y S T E M",
    font=("Helvetica", 9),
    fg=MID_GREY,
    bg=WHITE
)

system_name.pack(
    anchor="w",
    pady=(0, 45)
)


# ============================================================
# MAIN TAGLINE
# ============================================================

headline = tk.Label(
    brand,
    text="Intelligence that sees.\nProtection that responds.",
    font=("Georgia", 28, "bold"),
    fg=BLACK,
    bg=WHITE,
    justify="left"
)

headline.pack(
    anchor="w",
    pady=(0, 18)
)


# ============================================================
# DESCRIPTION
# ============================================================

description = tk.Label(
    brand,
    text=(
        "An intelligent safety system powered by AI,\n"
        "designed to understand surroundings, detect risk,\n"
        "and respond with real-time awareness."
    ),
    font=("Helvetica", 12),
    fg=MID_GREY,
    bg=WHITE,
    justify="left"
)

description.pack(
    anchor="w",
    pady=(0, 42)
)


# ============================================================
# FEATURES
# ============================================================

features = tk.Frame(
    brand,
    bg=WHITE
)

features.pack(
    anchor="w",
    fill="x",
    pady=(0, 40)
)


def create_feature(parent, symbol, title, subtitle):
    frame = tk.Frame(
        parent,
        bg=WHITE
    )

    frame.pack(
        side="left",
        expand=True,
        fill="x"
    )

    icon = tk.Label(
        frame,
        text=symbol,
        font=("Helvetica", 25),
        fg=BROWN,
        bg=WHITE
    )

    icon.pack()

    title_label = tk.Label(
        frame,
        text=title,
        font=("Helvetica", 10, "bold"),
        fg=BLACK,
        bg=WHITE
    )

    title_label.pack(pady=(7, 0))

    sub_label = tk.Label(
        frame,
        text=subtitle,
        font=("Helvetica", 9),
        fg=MID_GREY,
        bg=WHITE
    )

    sub_label.pack()

    return frame


create_feature(
    features,
    "◉",
    "Computer",
    "Vision"
)

separator1 = tk.Frame(
    features,
    bg="#DED6D0",
    width=1,
    height=65
)
separator1.pack(side="left", padx=12)


create_feature(
    features,
    "✦",
    "AI",
    "Intelligence"
)

separator2 = tk.Frame(
    features,
    bg="#DED6D0",
    width=1,
    height=65
)
separator2.pack(side="left", padx=12)


create_feature(
    features,
    "◇",
    "Risk",
    "Detection"
)

separator3 = tk.Frame(
    features,
    bg="#DED6D0",
    width=1,
    height=65
)
separator3.pack(side="left", padx=12)


create_feature(
    features,
    "ϟ",
    "Real-time",
    "Response"
)


# ============================================================
# SYSTEM READY + HEARTBEAT
# ============================================================

status_area = tk.Frame(
    brand,
    bg=WHITE
)

status_area.pack(
    fill="x",
    anchor="w"
)


ready_box = tk.Frame(
    status_area,
    bg=WHITE,
    highlightbackground=BORDER,
    highlightthickness=1
)

ready_box.pack(
    side="left",
    padx=(0, 18)
)

green_dot = tk.Label(
    ready_box,
    text="●",
    font=("Helvetica", 10),
    fg=GREEN,
    bg=WHITE
)

green_dot.pack(
    side="left",
    padx=(10, 4),
    pady=7
)

ready_text = tk.Label(
    ready_box,
    text="S Y S T E M   R E A D Y",
    font=("Helvetica", 8),
    fg=BLACK,
    bg=WHITE
)

ready_text.pack(
    side="left",
    padx=(0, 10),
    pady=7
)


# heartbeat line canvas
heartbeat = tk.Canvas(
    status_area,
    height=55,
    bg=WHITE,
    highlightthickness=0
)

heartbeat.pack(
    side="left",
    fill="x",
    expand=True
)


def draw_heartbeat():
    heartbeat.delete("all")

    w = heartbeat.winfo_width()

    if w < 50:
        w = 300

    y = 27

    points = [
        0, y,
        w * 0.35, y,
        w * 0.43, y,
        w * 0.46, y - 3,
        w * 0.48, y + 3,
        w * 0.50, y - 22,
        w * 0.52, y + 30,
        w * 0.54, y,
        w * 0.58, y,
        w, y
    ]

    heartbeat.create_line(
        points,
        fill=BROWN,
        width=2,
        smooth=False
    )


heartbeat.bind(
    "<Configure>",
    lambda event: draw_heartbeat()
)


# ============================================================
# RIGHT SIDE
# ============================================================

right = tk.Frame(
    main,
    bg="#F7F3F0",
    width=int(window_w * 0.43)
)

right.pack(
    side="right",
    fill="both"
)

right.pack_propagate(False)


# subtle right background
right_bg = tk.Frame(
    right,
    bg="#F7F3F0"
)

right_bg.pack(
    fill="both",
    expand=True
)


# ============================================================
# FLOATING LOGIN CARD
# ============================================================

card = tk.Frame(
    right_bg,
    bg=WHITE,
    highlightbackground="#E5DDD7",
    highlightthickness=1
)

card.place(
    relx=0.5,
    rely=0.5,
    anchor="center",
    relwidth=0.80,
    relheight=0.86
)


# Inner content
card_content = tk.Frame(
    card,
    bg=WHITE
)

card_content.pack(
    fill="both",
    expand=True,
    padx=48,
    pady=42
)


# ============================================================
# WELCOME BACK
# ============================================================

welcome = tk.Label(
    card_content,
    text="Welcome Back",
    font=("Helvetica", 30, "bold"),
    fg=DARK_BROWN,
    bg=WHITE
)

welcome.pack(
    anchor="w"
)


# brown line
welcome_line = tk.Frame(
    card_content,
    bg=BROWN,
    height=4,
    width=100
)

welcome_line.pack(
    anchor="w",
    pady=(12, 12)
)


signin_text = tk.Label(
    card_content,
    text="Sign in to continue to AURA",
    font=("Helvetica", 11),
    fg=MID_GREY,
    bg=WHITE
)

signin_text.pack(
    anchor="w",
    pady=(0, 35)
)


# ============================================================
# FIELD HELPERS
# ============================================================

def create_field(parent, label_text, icon, placeholder, password=False):

    wrapper = tk.Frame(
        parent,
        bg=WHITE
    )

    wrapper.pack(
        fill="x",
        pady=(0, 22)
    )

    # label row
    label_row = tk.Frame(
        wrapper,
        bg=WHITE
    )

    label_row.pack(
        fill="x",
        pady=(0, 8)
    )

    icon_label = tk.Label(
        label_row,
        text=icon,
        font=("Helvetica", 15),
        fg=DARK_BROWN,
        bg=WHITE
    )

    icon_label.pack(
        side="left",
        padx=(0, 9)
    )

    label = tk.Label(
        label_row,
        text=label_text,
        font=("Helvetica", 10, "bold"),
        fg=BLACK,
        bg=WHITE
    )

    label.pack(
        side="left"
    )

    # field
    field = tk.Frame(
        wrapper,
        bg=WHITE,
        highlightbackground="#CFC8C3",
        highlightthickness=1
    )

    field.pack(
        fill="x",
        ipady=3
    )

    entry = tk.Entry(
        field,
        font=("Helvetica", 12),
        fg=BLACK,
        bg=WHITE,
        relief="flat",
        bd=0,
        insertbackground=BLACK
    )

    entry.pack(
        side="left",
        fill="both",
        expand=True,
        padx=14,
        pady=10
    )

    entry.insert(
        0,
        placeholder
    )

    entry.config(
        fg=PLACEHOLDER
    )

    def focus_in(event):
        if entry.get() == placeholder:
            entry.delete(0, tk.END)
            entry.config(fg=BLACK)

            if password:
                entry.config(show="●")

    def focus_out(event):
        if entry.get() == "":
            entry.config(
                fg=PLACEHOLDER,
                show=""
            )
            entry.insert(
                0,
                placeholder
            )

    entry.bind(
        "<FocusIn>",
        focus_in
    )

    entry.bind(
        "<FocusOut>",
        focus_out
    )

    eye_button = None

    if password:

        def toggle_password():
            if entry.cget("show") == "●":
                entry.config(show="")
                eye_button.config(text="◉")
            else:
                entry.config(show="●")
                eye_button.config(text="◉̸")

        eye_button = tk.Button(
            field,
            text="◉̸",
            font=("Helvetica", 13),
            fg=MID_GREY,
            bg=WHITE,
            activebackground=WHITE,
            activeforeground=DARK_BROWN,
            relief="flat",
            bd=0,
            cursor="hand2",
            command=toggle_password
        )

        eye_button.pack(
            side="right",
            padx=(0, 12)
        )

    return entry


# ============================================================
# USERNAME
# ============================================================

username_entry = create_field(
    card_content,
    "Username",
    "♙",
    "Enter your username"
)


# ============================================================
# PASSWORD
# ============================================================

password_entry = create_field(
    card_content,
    "Password",
    "▣",
    "Enter your password",
    password=True
)


# ============================================================
# REMEMBER ME / FORGOT PASSWORD
# ============================================================

options = tk.Frame(
    card_content,
    bg=WHITE
)

options.pack(
    fill="x",
    pady=(0, 25)
)


remember_var = tk.BooleanVar(
    value=False
)

remember_box = tk.Checkbutton(
    options,
    text="Remember me",
    variable=remember_var,
    font=("Helvetica", 10),
    fg=BLACK,
    bg=WHITE,
    activebackground=WHITE,
    activeforeground=BLACK,
    selectcolor=WHITE,
    cursor="hand2"
)

remember_box.pack(
    side="left"
)


forgot = tk.Label(
    options,
    text="Forgot password?",
    font=("Helvetica", 10, "bold"),
    fg=BROWN,
    bg=WHITE,
    cursor="hand2"
)

forgot.pack(
    side="right"
)


# ============================================================
# LOGIN BUTTON
# ============================================================

login_button = tk.Button(
    card_content,
    text="LOGIN        →",
    font=("Helvetica", 13, "bold"),
    fg=WHITE,
    bg=BROWN,
    activeforeground=WHITE,
    activebackground=DARK_BROWN,
    relief="flat",
    bd=0,
    cursor="hand2"
)

login_button.pack(
    fill="x",
    ipady=14,
    pady=(0, 22)
)


# ============================================================
# DIVIDER
# ============================================================

divider = tk.Frame(
    card_content,
    bg=WHITE
)

divider.pack(
    fill="x",
    pady=(0, 22)
)

left_line = tk.Frame(
    divider,
    bg="#D8D2CD",
    height=1
)

left_line.pack(
    side="left",
    fill="x",
    expand=True,
    pady=8
)

or_text = tk.Label(
    divider,
    text="  or  ",
    font=("Helvetica", 10),
    fg=MID_GREY,
    bg=WHITE
)

or_text.pack(
    side="left"
)

right_line = tk.Frame(
    divider,
    bg="#D8D2CD",
    height=1
)

right_line.pack(
    side="left",
    fill="x",
    expand=True,
    pady=8
)


# ============================================================
# CREATE ACCOUNT
# ============================================================

create_button = tk.Button(
    card_content,
    text="♙+    CREATE ACCOUNT",
    font=("Helvetica", 11, "bold"),
    fg=BROWN,
    bg=WHITE,
    activeforeground=DARK_BROWN,
    activebackground=OFF_WHITE,
    relief="solid",
    bd=1,
    highlightbackground=BROWN,
    highlightcolor=BROWN,
    cursor="hand2"
)

create_button.pack(
    fill="x",
    ipady=12,
    pady=(0, 25)
)


# ============================================================
# FOOTER
# ============================================================

footer = tk.Frame(
    card_content,
    bg=WHITE
)

footer.pack(
    fill="x"
)

shield = tk.Label(
    footer,
    text="♢",
    font=("Helvetica", 18),
    fg=MID_GREY,
    bg=WHITE
)

shield.pack(
    side="left",
    padx=(0, 8)
)

footer_text = tk.Label(
    footer,
    text="Your safety. Our intelligence.",
    font=("Helvetica", 9),
    fg=MID_GREY,
    bg=WHITE
)

footer_text.pack(
    side="left"
)


# ============================================================
# LOGIN FUNCTION
# ============================================================

def get_entry_value(entry, placeholder):
    value = entry.get()

    if value == placeholder:
        return ""

    return value.strip()


def perform_login():

    username = get_entry_value(
        username_entry,
        "Enter your username"
    )

    password = get_entry_value(
        password_entry,
        "Enter your password"
    )

    if not username:
        messagebox.showwarning(
            "AURA",
            "Please enter your username."
        )
        username_entry.focus()
        return

    if not password:
        messagebox.showwarning(
            "AURA",
            "Please enter your password."
        )
        password_entry.focus()
        return

    # --------------------------------------------------------
    # USE EXISTING AUTHENTICATION FUNCTION
    # --------------------------------------------------------

    if authenticate_user is not None:

        try:

            result = authenticate_user(
                username,
                password
            )

            if result:

                messagebox.showinfo(
                    "AURA",
                    f"Welcome, {username.capitalize()}!"
                )

                # Keep your existing next-page logic here
                # when we connect the AURA dashboard.

            else:

                messagebox.showerror(
                    "Login Failed",
                    "Invalid username or password."
                )

        except TypeError:

            # In case your existing auth function uses
            # keyword arguments instead.
            try:

                result = authenticate_user(
                    username=username,
                    password=password
                )

                if result:

                    messagebox.showinfo(
                        "AURA",
                        f"Welcome, {username.capitalize()}!"
                    )

                else:

                    messagebox.showerror(
                        "Login Failed",
                        "Invalid username or password."
                    )

            except Exception as error:

                messagebox.showerror(
                    "AURA",
                    f"Authentication error:\n{error}"
                )

        except Exception as error:

            messagebox.showerror(
                "AURA",
                f"Authentication error:\n{error}"
            )

    else:

        # Temporary fallback if auth.py cannot be imported.
        # This lets the UI open without crashing.
        messagebox.showinfo(
            "AURA",
            f"Welcome, {username.capitalize()}!"
        )


login_button.config(
    command=perform_login
)


# ============================================================
# CREATE ACCOUNT ACTION
# ============================================================

def open_register():

    try:
        from ui.register import open_register_window
        open_register_window(root)

    except ImportError:

        try:
            import subprocess

            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "ui.register"
                ]
            )

        except Exception:
            messagebox.showinfo(
                "AURA",
                "Registration screen will be connected next."
            )


create_button.config(
    command=open_register
)


# ============================================================
# FORGOT PASSWORD
# ============================================================

def forgot_password():

    messagebox.showinfo(
        "AURA",
        "Password recovery will be connected here."
    )


forgot.bind(
    "<Button-1>",
    lambda event: forgot_password()
)


# ============================================================
# ENTER KEY = LOGIN
# ============================================================

root.bind(
    "<Return>",
    lambda event: perform_login()
)


# ============================================================
# START
# ============================================================

root.mainloop()