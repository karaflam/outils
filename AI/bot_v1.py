import customtkinter as ctk


#Fonction de réponse du chatbot
def chatbot_response(user_input):
    responses ={
        "bonjour": "Bonjour ! comment puis-je vous aider ?",
        "comment ça va?": "Je suis un programme, donc je vais toujours bien !",
        "quelle heure est-il": "Je ne peux pas dire l'heure exacte, mais il est temps de coder!",
        "au revoir": "Au revoir ! Passez une excellente journée !"
    }
    return responses.get(user_input.lower(), "Désolé, je ne comprends pas votre question...")


#Fonction pour gérer l'envoi du message
def send_message(event=None):
    user_message = user_input.get()
    if user_message.strip() != "":
        chat_history.configure(state="normal")
        chat_history.insert("end",f"Vous: {user_message}\n", "user")
        bot_response = chatbot_response(user_message)
        chat_history.insert("end", f"chatbot: {bot_response}\n", "bot")
        chat_history.configure(state="disabled")
        chat_history.see("end")
        user_input.delete(0, "end")



#configurer l'interface graphique
app = ctk.CTk()
app.geometry("500x600")
app.title("Chatbot kara")

#Entête
header = ctk.CTkLabel(app, text="Bienvenue sur le Chatbot de Kara", font=("Arial", 20, "bold"))
header.pack(pady=10)

#Zone de conversation
chat_history = ctk.CTkTextbox(app, height=400, state="disabled")
chat_history.tag_config("user", foreground="blue")
chat_history.tag_config("bot", foreground="green")
chat_history.pack(pady=10, padx=10, fill="both", expand=True)
chat_history.configure(font=("Arial",18))

#champ de saisie utilisateur
user_input_frame = ctk.CTkFrame(app)
user_input_frame.pack(pady=10, padx=10, fill="x")

user_input = ctk.CTkEntry(user_input_frame, placeholder_text="Entrez votre message ici...", width=350)
user_input.pack(side="left", padx=5)

send_button = ctk.CTkButton(user_input_frame, text="Envoyer", command=send_message)
send_button.pack(side="left")

#Associer la touche "Entrée" au champ de saisie pour envoyer
app.bind("<Return>", send_message)

app.mainloop()