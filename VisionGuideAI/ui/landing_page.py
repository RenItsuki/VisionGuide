from __future__ import annotations

import tkinter as tk


def make_button(parent: tk.Misc, text: str, command, accent: bool = False) -> tk.Button:
    return tk.Button(
        parent,
        text=text,
        command=command,
        font=("Segoe UI Semibold", 13),
        bg="#37d4a7" if accent else "#253143",
        fg="#07130f" if accent else "#f4f8fc",
        activebackground="#70e5c4" if accent else "#34445c",
        activeforeground="#07130f" if accent else "white",
        relief="flat",
        bd=0,
        padx=24,
        pady=12,
        cursor="hand2",
    )
