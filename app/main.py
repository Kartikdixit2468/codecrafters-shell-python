import sys


def main():
    # TODO: Uncomment the code below to pass the first stage

    tools = ['echo', 'exit', 'type']
    
    while True:
        sys.stdout.write("$ ")
        command = input().strip()

        if command == "exit":
            break

        elif command.lower().startswith("echo "):
            print(command.strip()[5:])

        elif command.lower().startswith("type"):
            
            main_command = command[5:].strip()

            if main_command in tools:
                print(f"{main_command} is a shell builtin")
            
            else:
                print(f"{main_command} command not found")

            
        elif command.lower() == "type":
            print("type: This is a simple type command. It does not perform any action.")
        
        elif command.lower() == "echo":
            print("echo: This is a simple echo command. Please provide a string to echo.")

        else:
                print(f"{command}: command not found")

if __name__ == "__main__":
    main()
