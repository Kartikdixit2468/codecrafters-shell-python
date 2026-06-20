import sys
import os
import subprocess


def check_if_command_exists(command):
    path = os.environ.get("PATH")
    if not path:
        return (False, None)
    directories = path.split(os.pathsep)
    for directory in directories:
        full_path = os.path.join(directory, command)
        if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
            return (True, full_path)
    
    return (False, None)

def parse_args(command):
    args = []
    current_arg = None
    in_single_quotes = False
    in_double_quotes = False
    escape_next = False
    
    for char in command:
        if escape_next:
            if current_arg is None:
                current_arg = ""
            current_arg += char
            escape_next = False
            continue
            
        if char == '\\' and not in_single_quotes and not in_double_quotes:
            escape_next = True
            continue
            
        if char == "'" and not in_double_quotes:
            if current_arg is None:
                current_arg = ""
            in_single_quotes = not in_single_quotes
        elif char == '"' and not in_single_quotes:
            if current_arg is None:
                current_arg = ""
            in_double_quotes = not in_double_quotes
        elif char.isspace() and not in_single_quotes and not in_double_quotes:
            if current_arg is not None:
                args.append(current_arg)
                current_arg = None
        else:
            if current_arg is None:
                current_arg = ""
            current_arg += char
            
    if current_arg is not None:
        args.append(current_arg)
        
    return args

def main():
    tools = ['echo', 'exit', 'type', 'pwd', 'cd']
    
    while True:
        sys.stdout.write("$ ")
        sys.stdout.flush()
        try:
            command = input().strip()
        except EOFError:
            break
            
        if not command:
            continue

        args = parse_args(command)
        if not args:
            continue
            
        cmd_name = args[0]

        if cmd_name == "exit":
            if len(args) > 1 and args[1] == "0":
                break
            break

        elif cmd_name == "echo":
            print(" ".join(args[1:]))

        elif cmd_name == "pwd":
            print(os.getcwd())

        elif cmd_name == "cd":
            if len(args) > 1:
                path = args[1]
                if path.startswith("~"):
                    path = os.path.expanduser(path)
                    if path.startswith("~"): 
                        path = path.replace("~", os.environ.get("HOME", ""))
                try:
                    os.chdir(path)
                except FileNotFoundError:
                    print(f"cd: {path}: No such file or directory")

        elif cmd_name == "type":
            if len(args) < 2:
                print("type: Please provide a command to check.")
                continue
            
            main_command = args[1]
            if main_command in tools:
                print(f"{main_command} is a shell builtin")
            else:
                exists, full_path = check_if_command_exists(main_command)
                if exists:
                    print(f"{main_command} is {full_path}")
                else:
                    print(f"{main_command} not found")

        else:
            exists, full_path = check_if_command_exists(cmd_name)
            if exists:
                subprocess.run(args)
            else:
                print(f"{command}: command not found")

if __name__ == "__main__":
    main()
