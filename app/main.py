import sys
import os
import subprocess


def check_if_command_exists(command):
    path = os.environ.get("PATH")
    directories = path.split(os.pathsep)
    for directory in directories:
        full_path = os.path.join(directory, command)
        # print(full_path)
        # if os.path.exists(full_path):
        if os.path.isfile(full_path) and os.access(full_path, os.X_OK):

            return (True, full_path)
    
    return (False, None)

def main():
    # TODO: Uncomment the code below to pass the first stage

    tools = ['echo', 'exit', 'type', 'pwd', 'cd']
    
    while True:
        sys.stdout.write("$ ")
        command = input().strip()

        if command == "exit":
            break

        elif command.lower().startswith("echo "):
            print(command.strip()[5:])

        elif command == "pwd":
            print(os.getcwd())

        elif command.startswith("cd "):
            path = command[3:].strip()
            
            if path.startswith("~"):
                path = os.path.expanduser(path)
                # Ensure we fall back to replacing it manually if expanduser doesn't catch it correctly in tests
                if path.startswith("~"): 
                    path = path.replace("~", os.environ.get("HOME", ""))

            try:
                os.chdir(path)
            except FileNotFoundError:
                print(f"cd: {path}: No such file or directory")

    
        #  Type command implementation
        elif command.lower().startswith("type"):
            main_command = command[5:].strip()
            if(not main_command):
                print("type: Please provide a command to check.")
                continue
            elif main_command in tools:
                print(f"{main_command} is a shell builtin")

            else:
                check_command = check_if_command_exists(main_command)
                if check_command[0]:
                    print(f"{main_command} is {check_command[1]}")
                else:
                    print(f"{main_command} not found")
        

        # Command information 
        elif command.lower() == "type":
            print("type: This is a simple type command. It does not perform any action.")
        
        elif command.lower() == "echo":
            print("echo: This is a simple echo command. Please provide a string to echo.")

        else:
            args = command.split()
            if not args:
                continue
            cmd_name = args[0]
            exists, full_path = check_if_command_exists(cmd_name)
            
            if exists:
                subprocess.run(args)
            else:
                print(f"{command}: command not found")

if __name__ == "__main__":
    main()
