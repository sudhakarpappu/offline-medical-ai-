from graph.workflow import medical_graph
from tools.memory import save_message
from tools.text_to_speech import speak

def main():
    print(" Offline Medical Assistant (type 'exit' to quit)\n")

    while True:
        user_input = input("You: ")

        if user_input.lower() == "exit":
            break

        save_message("user", user_input)

        state = {
            "input": user_input,
            "context": None,
            "response": None
        }

        result = medical_graph.invoke(state)
        reply = result["response"]

        save_message("assistant", reply)

        print("\nAssistant:", reply)
        speak(reply)

if __name__ == "__main__":
    main()
