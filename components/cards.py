import customtkinter as ctk

from services.theme_service import category_color


def category_chip(parent, category):
    """Label kecil berwarna berisi nama kategori."""
    return ctk.CTkLabel(
        parent, text=f" {category} ", fg_color=category_color(category),
        text_color="white", corner_radius=8, height=20,
        font=ctk.CTkFont(size=11, weight="bold"),
    )