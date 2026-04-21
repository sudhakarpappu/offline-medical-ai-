import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os
import sys

# Import your custom modules
from graph.workflow import medical_graph
from tools.memory import save_message, get_chat_history, get_history_previews, save_document_info, get_uploaded_reports
from tools.text_to_speech import speak
from tools.speech_to_text import listen
from tools.pdf_tool import extract_text  # Ensure this function exists in pdf_tool.py

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class MedicalAssistantGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Offline Medical AI Assistant")
        self.geometry("1100x750")

        # --- Variables ---
        self.tts_enabled = ctk.BooleanVar(value=False)

        # --- Layout ---
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar ---
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        self.logo_label = ctk.CTkLabel(self.sidebar, text="Medical Records", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.pack(pady=20, padx=10)

        # Tabs for History and Reports
        self.tabview = ctk.CTkTabview(self.sidebar, width=230)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.chat_tab = self.tabview.add("Chats")
        self.report_tab = self.tabview.add("Reports")

        self.chat_list_frame = ctk.CTkScrollableFrame(self.chat_tab)
        self.chat_list_frame.pack(fill="both", expand=True)

        self.report_list_frame = ctk.CTkScrollableFrame(self.report_tab)
        self.report_list_frame.pack(fill="both", expand=True)

        # --- Main Chat Window ---
        self.chat_container = ctk.CTkFrame(self, fg_color="transparent")
        self.chat_container.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)

        self.chat_display = ctk.CTkTextbox(self.chat_container, state="disabled", wrap="word", font=("Arial", 14))
        self.chat_display.pack(expand=True, fill="both", pady=(0, 20))

        # --- Input Controls ---
        self.controls_frame = ctk.CTkFrame(self.chat_container, height=100)
        self.controls_frame.pack(fill="x", side="bottom")

        self.upload_btn = ctk.CTkButton(self.controls_frame, text="📎 Report", width=100, command=self.upload_report_handler)
        self.upload_btn.pack(side="left", padx=10, pady=10)

        self.user_input = ctk.CTkEntry(self.controls_frame, placeholder_text="Describe symptoms or ask about reports...", height=40)
        self.user_input.pack(side="left", fill="x", expand=True, padx=5, pady=10)
        self.user_input.bind("<Return>", lambda e: self.send_message())

        self.mic_btn = ctk.CTkButton(self.controls_frame, text="🎤", width=40, command=self.start_voice_input)
        self.mic_btn.pack(side="left", padx=5, pady=10)

        self.send_btn = ctk.CTkButton(self.controls_frame, text="Send", width=100, command=self.send_message)
        self.send_btn.pack(side="left", padx=10, pady=10)

        # --- Settings (Bottom Sidebar) ---
        self.tts_switch = ctk.CTkSwitch(self.sidebar, text="Voice Response", variable=self.tts_enabled)
        self.tts_switch.pack(pady=20)

        # Initial Load
        self.refresh_sidebar_content()

    def refresh_sidebar_content(self):
        # Clear existing
        for w in self.chat_list_frame.winfo_children(): w.destroy()
        for w in self.report_list_frame.winfo_children(): w.destroy()

        # Load Chat Previews
        previews = get_history_previews()
        for p in previews:
            btn = ctk.CTkButton(self.chat_list_frame, text=p, fg_color="transparent", anchor="w", font=("Arial", 11))
            btn.pack(fill="x", pady=2)

        # Load Report Previews
        reports = get_uploaded_reports()
        for name, path in reports:
            btn = ctk.CTkButton(self.report_list_frame, text=f"📄 {name}", 
                                fg_color="transparent", anchor="w", 
                                command=lambda p=path: self.open_file(p))
            btn.pack(fill="x", pady=2)

    def open_file(self, path):
        try:
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open file: {e}")

    def update_chat(self, sender, message):
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", f"{sender}: {message}\n\n")
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def upload_report_handler(self):
        file_path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf"), ("Text Files", "*.txt")])
        if file_path:
            file_name = os.path.basename(file_path)
            self.update_chat("System", f"Uploading {file_name}...")
            
            # Process in background
            threading.Thread(target=self.process_pdf_background, args=(file_path, file_name,), daemon=True).start()

    def process_pdf_background(self, path, name):
        try:
            # 1. Create the destination path in the 'data' folder
            dest_folder = "data"
            if not os.path.exists(dest_folder):
                os.makedirs(dest_folder)
            
            dest_path = os.path.join(dest_folder, name)
            
            # 2. Copy the file to the project data folder
            shutil.copy(path, dest_path)
            
            # 3. Extract text
            text = extract_text(dest_path)
            
            # 4. Save to DB (storing the full text in 'summary' for the LLM to use)
            save_document_info(name, dest_path, text) 
            
            self.after(0, self.refresh_sidebar_content)
            self.after(0, lambda: self.update_chat("System", f"Report '{name}' saved to data/ and indexed."))
        except Exception as e:
            self.after(0, lambda: self.update_chat("System", f"Error: {e}"))
    def start_voice_input(self):
        self.mic_btn.configure(state="disabled", text="⌛")
        def v_thread():
            text = listen()
            if text:
                self.after(0, lambda: self.send_message(text))
            self.after(0, lambda: self.mic_btn.configure(state="normal", text="🎤"))
        threading.Thread(target=v_thread, daemon=True).start()

    def send_message(self, text=None):
        msg = text or self.user_input.get()
        if not msg: return
        
        self.user_input.delete(0, "end")
        self.update_chat("You", msg)
        save_message("user", msg)

        # Run AI processing
        threading.Thread(target=self.get_ai_reply, args=(msg,), daemon=True).start()

    def get_ai_reply(self, prompt):
        self.send_btn.configure(state="disabled", text="Thinking...")
        
        try:
            from tools.memory import get_latest_report_content
            latest_report = get_latest_report_content()
            
            # Construct a 'Rich Prompt' that includes the report if it exists
            if latest_report:
                full_context_prompt = (
                    f"Use the following medical report context to answer the user's question. "
                    f"If the question is unrelated to the report, answer normally.\n\n"
                    f"REPORT CONTEXT: {latest_report[:3000]}\n\n" # Limit to 3k chars for speed
                    f"USER QUESTION: {prompt}"
                )
            else:
                full_context_prompt = prompt

            state = {"input": full_context_prompt, "context": None, "response": None}
            result = medical_graph.invoke(state)
            reply = result["response"]
            
            self.after(0, lambda: self.update_chat("Assistant", reply))
            save_message("assistant", reply)
            
            if self.tts_enabled.get():
                speak(reply)
                    
        except Exception as e:
            self.after(0, lambda: self.update_chat("System", f"AI Error: {e}"))
        finally:
            self.after(0, lambda: self.send_btn.configure(state="normal", text="Send"))

if __name__ == "__main__":
    app = MedicalAssistantGUI()
    app.mainloop()