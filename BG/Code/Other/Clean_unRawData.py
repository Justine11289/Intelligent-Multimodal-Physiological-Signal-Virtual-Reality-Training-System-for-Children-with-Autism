import os

def keep_only_with_keyword(base_path, keep_keyword, dry_run=True):
    """
    KEEP files that contain the keep_keyword. DELETE everything else.
    """
    if not os.path.exists(base_path):
        print(f"Error: Path not found -> {base_path}")
        return

    print(f"--- Running KEEP ONLY mode ({'PREVIEW' if dry_run else 'LIVE'}) ---")
    count = 0
    for root, dirs, files in os.walk(base_path):
        for file_name in files:
            if keep_keyword not in file_name:
                file_path = os.path.join(root, file_name)
                if dry_run:
                    print(f"[PREVIEW] To be deleted (Missing '{keep_keyword}'): {file_path}")
                else:
                    os.remove(file_path)
                    print(f"[DELETED]: {file_path}")
                count += 1
    print(f"Total files handled: {count}\n")


def delete_files_with_keyword(base_path, delete_keyword, dry_run=True):
    """
    DELETE files that contain the delete_keyword.
    """
    if not os.path.exists(base_path):
        print(f"Error: Path not found -> {base_path}")
        return

    print(f"--- Running DELETE SPECIFIC mode ({'PREVIEW' if dry_run else 'LIVE'}) ---")
    count = 0
    for root, dirs, files in os.walk(base_path):
        for file_name in files:
            if delete_keyword in file_name:
                file_path = os.path.join(root, file_name)
                if dry_run:
                    print(f"[PREVIEW] To be deleted (Contains '{delete_keyword}'): {file_path}")
                else:
                    os.remove(file_path)
                    print(f"[DELETED]: {file_path}")
                count += 1
    print(f"Total files handled: {count}\n")

# --- CONFIGURATION ---
path_to_data = r"C:\Users\User\Project\ASD\Data\Pico\NoIRB\EV"

# Set dry_run=False to execute real deletion
is_dry_run = False 


keep_only_with_keyword(path_to_data, "asdpico_", dry_run=is_dry_run)


# delete_files_with_keyword(path_to_data, "PSD", dry_run=is_dry_run)