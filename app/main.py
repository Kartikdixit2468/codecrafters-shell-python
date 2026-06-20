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
    
    i = 0
    while i < len(command):
        char = command[i]
        
        if in_single_quotes:
            if char == "'":
                in_single_quotes = False
            else:
                if current_arg is None:
                    current_arg = ""
                current_arg += char
            i += 1
            continue
            
        if in_double_quotes:
            if char == '"':
                in_double_quotes = False
            elif char == '\\':
                if i + 1 < len(command):
                    next_char = command[i+1]
                    if next_char in ['"', '\\', '$', '`', '\n']:
                        if current_arg is None:
                            current_arg = ""
                        current_arg += next_char
                        i += 2
                        continue
                if current_arg is None:
                    current_arg = ""
                current_arg += char
            else:
                if current_arg is None:
                    current_arg = ""
                current_arg += char
            i += 1
            continue
            
        if char == '\\':
            if i + 1 < len(command):
                if current_arg is None:
                    current_arg = ""
                current_arg += command[i+1]
                i += 2
                continue
            else:
                i += 1
                continue
        elif char == "'":
            if current_arg is None:
                current_arg = ""
            in_single_quotes = True
        elif char == '"':
            if current_arg is None:
                current_arg = ""
            in_double_quotes = True
        elif char.isspace():
            if current_arg is not None:
                args.append(current_arg)
                current_arg = None
        else:
            if current_arg is None:
                current_arg = ""
            current_arg += char
            
        i += 1
        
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
