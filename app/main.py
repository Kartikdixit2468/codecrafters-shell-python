import sys


def main():
    # TODO: Uncomment the code below to pass the first stage
    while True:
        sys.stdout.write("$ ")
        command = input().strip()

        if command == "exit":
            break

        elif command.lower().startswith("echo "):
            print(command.strip()[5:])
        
        elif command.lower() == "echo":
            print("echo: This is a simple echo command. Please provide a string to echo.")

        else:
            print(f"{command}: command not found")

if __name__ == "__main__":
    main()
