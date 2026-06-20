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

def execute_single_command(args, in_f, out_f, err_f, run_in_background, background_jobs, command_str, tools):
    cmd_name = args[0]
    
    if cmd_name == "exit":
        if len(args) > 1:
            sys.exit(int(args[1]))
        else:
            sys.exit(0)
    elif cmd_name == "echo":
        print(" ".join(args[1:]), file=out_f)
        out_f.flush()
    elif cmd_name == "type":
        if len(args) < 2:
            print("type: Please provide a command to check.", file=err_f)
            return None
        main_command = args[1]
        if main_command in tools:
            print(f"{main_command} is a shell builtin", file=out_f)
        else:
            exists, full_path = check_if_command_exists(main_command)
            if exists:
                print(f"{main_command} is {full_path}", file=out_f)
            else:
                print(f"{main_command} not found", file=err_f)
        out_f.flush()
        err_f.flush()
    elif cmd_name == "pwd":
        print(os.getcwd(), file=out_f)
        out_f.flush()
    elif cmd_name == "cd":
        path = args[1]
        if path == "~":
            path = os.environ.get("HOME", "")
        if not os.path.isabs(path):
            path = os.path.join(os.getcwd(), path)
        path = os.path.normpath(path)
        if os.path.isdir(path):
            os.chdir(path)
        else:
            print(f"cd: {args[1]}: No such file or directory", file=err_f)
        err_f.flush()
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
            background_jobs[:] = [(j, p, c) for j, p, c in background_jobs if j not in jobs_to_remove]
        out_f.flush()
    else:
        exists, full_path = check_if_command_exists(cmd_name)
        if exists:
            s_in = in_f if in_f != sys.stdin else None
            s_out = out_f if out_f != sys.stdout else None
            s_err = err_f if err_f != sys.stderr else None
            if run_in_background:
                job_id = 1 if not background_jobs else max(j[0] for j in background_jobs) + 1
                process = subprocess.Popen(args, stdin=s_in, stdout=s_out, stderr=s_err)
                background_jobs.append((job_id, process, command_str))
                print(f"[{job_id}] {process.pid}")
                return process
            else:
                subprocess.run(args, stdin=s_in, stdout=s_out, stderr=s_err)
        else:
            print(f"{cmd_name}: command not found", file=err_f)
            err_f.flush()
    return None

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
            if "|" in args:
                chunks = []
                current_chunk = []
                for arg in args:
                    if arg == "|":
                        if current_chunk:
                            chunks.append(current_chunk)
                            current_chunk = []
                    else:
                        current_chunk.append(arg)
                if current_chunk:
                    chunks.append(current_chunk)
                
                processes = []
                prev_r = None
                
                for i, chunk in enumerate(chunks):
                    if not chunk:
                        continue
                        
                    is_last = (i == len(chunks) - 1)
                    
                    if not is_last:
                        r, w = os.pipe()
                    else:
                        r, w = None, None
                        
                    current_in = sys.stdin if prev_r is None else os.fdopen(prev_r, 'r')
                    current_out = out_f if is_last else os.fdopen(w, 'w')
                    
                    if chunk[0] in tools:
                        execute_single_command(chunk, current_in, current_out, err_f, False, background_jobs, command, tools)
                        p = None
                    else:
                        try:
                            s_in = current_in if current_in != sys.stdin else None
                            s_out = current_out if current_out != sys.stdout else None
                            s_err = err_f if err_f != sys.stderr else None
                            
                            p = subprocess.Popen(chunk, stdin=s_in, stdout=s_out, stderr=s_err)
                        except FileNotFoundError:
                            print(f"{chunk[0]}: command not found", file=err_f)
                            for proc in processes:
                                if proc:
                                    proc.kill()
                                    proc.wait()
                            if current_in != sys.stdin: current_in.close()
                            if current_out != out_f: current_out.close()
                            if not is_last and r is not None: os.close(r)
                            processes = []
                            break
                            
                    processes.append(p)
                    
                    if current_in != sys.stdin:
                        current_in.close()
                        
                    if current_out != out_f:
                        current_out.close()
                        
                    prev_r = r

                if processes:
                    last_p = processes[-1]
                    if run_in_background and last_p:
                        job_id = 1 if not background_jobs else max(j[0] for j in background_jobs) + 1
                        background_jobs.append((job_id, last_p, command))
                        print(f"[{job_id}] {last_p.pid}")
                    else:
                        for p in processes:
                            if p: p.wait()
            else:
                execute_single_command(args, sys.stdin, out_f, err_f, run_in_background, background_jobs, command, tools)
        finally:
            if out_redirect_file and out_f is not sys.stdout:
                out_f.close()
            if err_redirect_file and err_f is not sys.stderr:
                err_f.close()

if __name__ == "__main__":
    main()
