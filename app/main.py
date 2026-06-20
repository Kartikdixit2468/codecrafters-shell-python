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
    tools = ['echo', 'exit', 'type', 'pwd', 'cd', 'jobs']
    background_jobs = []
    
    while True:
        jobs_to_remove = []
        for i, (jid, proc, cmd) in enumerate(background_jobs):
            if i == len(background_jobs) - 1:
                marker = "+"
            elif i == len(background_jobs) - 2:
                marker = "-"
            else:
                marker = " "
                
            if proc.poll() is not None:
                status = "Done".ljust(24)
                cmd_without_ampersand = cmd
                if cmd_without_ampersand.endswith("&"):
                    cmd_without_ampersand = cmd_without_ampersand[:-1].rstrip()
                print(f"[{jid}]{marker}  {status}{cmd_without_ampersand}")
                jobs_to_remove.append(jid)
                
        if jobs_to_remove:
            background_jobs = [(j, p, c) for j, p, c in background_jobs if j not in jobs_to_remove]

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
            
        run_in_background = False
        if len(args) > 0 and args[-1] == "&":
            run_in_background = True
            args = args[:-1]
            
        if not args:
            continue
            
        out_redirect_file = None
        err_redirect_file = None
        out_append = False
        err_append = False
        
        i = 0
        while i < len(args):
            if args[i] in (">", "1>", ">>", "1>>"):
                if i + 1 < len(args):
                    out_redirect_file = args[i+1]
                    out_append = args[i] in (">>", "1>>")
                    args = args[:i] + args[i+2:]
                    continue
            elif args[i] in ("2>", "2>>"):
                if i + 1 < len(args):
                    err_redirect_file = args[i+1]
                    err_append = args[i] == "2>>"
                    args = args[:i] + args[i+2:]
                    continue
            i += 1
        
        if not args:
            continue
            
        cmd_name = args[0]
        
        out_f = sys.stdout
        if out_redirect_file:
            os.makedirs(os.path.dirname(out_redirect_file), exist_ok=True)
            mode = "a" if out_append else "w"
            out_f = open(out_redirect_file, mode)
            
        err_f = sys.stderr
        if err_redirect_file:
            os.makedirs(os.path.dirname(err_redirect_file), exist_ok=True)
            mode = "a" if err_append else "w"
            err_f = open(err_redirect_file, mode)

        try:
            if cmd_name == "exit":
                if len(args) > 1 and args[1] == "0":
                    break
                break
    
            elif cmd_name == "echo":
                print(" ".join(args[1:]), file=out_f)
    
            elif cmd_name == "pwd":
                print(os.getcwd(), file=out_f)
    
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
                        print(f"cd: {path}: No such file or directory", file=err_f)
    
            elif cmd_name == "type":
                if len(args) < 2:
                    print("type: Please provide a command to check.", file=err_f)
                    continue
                
                main_command = args[1]
                if main_command in tools:
                    print(f"{main_command} is a shell builtin", file=out_f)
                else:
                    exists, full_path = check_if_command_exists(main_command)
                    if exists:
                        print(f"{main_command} is {full_path}", file=out_f)
                    else:
                        print(f"{main_command} not found", file=err_f) # errors to stderr
    
            elif cmd_name == "jobs":
                jobs_to_remove = []
                for i, (jid, proc, cmd) in enumerate(background_jobs):
                    if i == len(background_jobs) - 1:
                        marker = "+"
                    elif i == len(background_jobs) - 2:
                        marker = "-"
                    else:
                        marker = " "
                        
                    if proc.poll() is None:
                        status = "Running".ljust(24)
                        print(f"[{jid}]{marker}  {status}{cmd}", file=out_f)
                    else:
                        status = "Done".ljust(24)
                        cmd_without_ampersand = cmd
                        if cmd_without_ampersand.endswith("&"):
                            cmd_without_ampersand = cmd_without_ampersand[:-1].rstrip()
                        print(f"[{jid}]{marker}  {status}{cmd_without_ampersand}", file=out_f)
                        jobs_to_remove.append(jid)
                        
                if jobs_to_remove:
                    background_jobs = [(j, p, c) for j, p, c in background_jobs if j not in jobs_to_remove]
    
            else:
                exists, full_path = check_if_command_exists(cmd_name)
                if exists:
                    s_out = out_f if out_redirect_file else None
                    s_err = err_f if err_redirect_file else None
                    
                    if "|" in args:
                        pipe_idx = args.index("|")
                        left_args = args[:pipe_idx]
                        right_args = args[pipe_idx+1:]
                        
                        p1 = subprocess.Popen(left_args, stdout=subprocess.PIPE)
                        
                        try:
                            p2 = subprocess.Popen(right_args, stdin=p1.stdout, stdout=s_out, stderr=s_err)
                        except FileNotFoundError:
                            print(f"{right_args[0]}: command not found", file=err_f)
                            p1.kill()
                            p1.wait()
                            continue
                            
                        p1.stdout.close()
                        
                        if run_in_background:
                            if not background_jobs:
                                job_id = 1
                            else:
                                job_id = max(j[0] for j in background_jobs) + 1
                            background_jobs.append((job_id, p2, command))
                            print(f"[{job_id}] {p2.pid}")
                        else:
                            p2.wait()
                            p1.wait()
                    else:
                        if run_in_background:
                            if not background_jobs:
                                job_id = 1
                            else:
                                job_id = max(j[0] for j in background_jobs) + 1
                            process = subprocess.Popen(args, stdout=s_out, stderr=s_err)
                            background_jobs.append((job_id, process, command))
                            print(f"[{job_id}] {process.pid}")
                        else:
                            subprocess.run(args, stdout=s_out, stderr=s_err)
                else:
                    print(f"{cmd_name}: command not found", file=err_f)
        finally:
            if out_redirect_file and out_f is not sys.stdout:
                out_f.close()
            if err_redirect_file and err_f is not sys.stderr:
                err_f.close()

if __name__ == "__main__":
    main()
