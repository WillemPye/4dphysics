import sys
from argparse import ArgumentParser

def run(path, service, target):
    l1 = "<!DOCTYPE reroute>\n"
    l2 = f"<service {service}>\n"
    l3 = f"<target {target}>\n"
    text = l1+l2+l3
    try:
        with open(path, "w") as f:
            f.write(text)
        return 0
    except Exception as e:
        print(f"Error writing to file: {e}")
        return 1


def main():
    parser = ArgumentParser(prog="make_route", description="Make a rereoute doc")
    parser.add_argument("--name", required=True, help="Incoming request url")
    parser.add_argument("--service", required=True, help="How to serve file")
    parser.add_argument("--target", required=True, help="File to serve, . seperator for python files, else /")
    args = parser.parse_args()
    
    path = f"routes/post/{args.name}"
    
    try:
        with open(path, "r") as f:
            contents = f.read()
        if len(contents) > 0:
            _continue = input("File already exists at {path}, would you like to overwrite it?(Y/y for yes, else no)\n")
            if _continue not in ("y","Y"):
                print("Exiting Now...")
                sys.exit(1)
    except KeyboardInterrupt:
        print("KeyboardInterrupt received. Exiting Now...")
        sys.exit(1)
    except FileNotFoundError: pass
    
    exit_code = run(path, args.service, args.target)
    print(f"Exit code: {exit_code}\nExiting Now...")
    sys.exit(exit_code)
    
if __name__ == "__main__":
    main()
