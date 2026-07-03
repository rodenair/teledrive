import argparse
import sys

from . import service


def main(argv=None):
    parser = argparse.ArgumentParser(prog="teledrive")
    sub = parser.add_subparsers(dest="command", required=True)

    upload_p = sub.add_parser("upload", help="upload a file to Telegram storage")
    upload_p.add_argument("path")

    get_p = sub.add_parser("get", help="download a file by name")
    get_p.add_argument("filename")
    get_p.add_argument("dest", nargs="?", help="destination path (default: filename in cwd)")

    sub.add_parser("list", help="list stored files")

    args = parser.parse_args(argv)

    if args.command == "upload":
        checksum = service.upload_file(args.path)
        print(f"uploaded {args.path} (sha256 {checksum})")
    elif args.command == "get":
        dest = args.dest or args.filename
        service.download_file(args.filename, dest)
        print(f"downloaded to {dest}")
    elif args.command == "list":
        rows = service.list_files()
        if not rows:
            print("no files stored")
        for filename, size, mime_type, created_at in rows:
            print(f"{created_at}  {size:>12}  {mime_type or '-':<24}  {filename}")


if __name__ == "__main__":
    sys.exit(main())
