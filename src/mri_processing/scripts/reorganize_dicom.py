"""CLI script to reorganize DICOM series by moving files into dicom subdirectory."""

from pathlib import Path
import shutil

import tyro

from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


def is_dicom_file(filepath: Path) -> bool:
    """Check if a file is likely a DICOM file.
    
    :param filepath: Path to check
    :return: True if likely DICOM file
    """
    if not filepath.is_file():
        return False
    
    # Skip known non-DICOM files
    skip_extensions = {'.md', '.yaml', '.yml', '.txt', '.log', '.py', '.json'}
    if filepath.suffix.lower() in skip_extensions:
        return False
    
    # Skip hidden files
    if filepath.name.startswith('.'):
        return False
    
    return True


def reorganize_series_directory(series_dir: Path, dry_run: bool = False) -> bool:
    """Reorganize a single series directory by moving DICOM files to dicom subdirectory.
    
    :param series_dir: Path to series directory
    :param dry_run: If True, only show what would be done without making changes
    :return: True if successful
    """
    if not series_dir.is_dir():
        logger.error(f"Not a directory: {series_dir}")
        return False
    
    # Check if already reorganized
    dicom_dir = series_dir / "dicom"
    if dicom_dir.exists() and dicom_dir.is_dir():
        # Check if there are DICOM files in the root
        root_dicom_files = [f for f in series_dir.iterdir() if is_dicom_file(f)]
        if not root_dicom_files:
            logger.info(f"Already organized: {series_dir.name}")
            return True
    
    # Find all DICOM files in the root directory
    dicom_files = [f for f in series_dir.iterdir() if is_dicom_file(f)]
    
    if not dicom_files:
        logger.info(f"No DICOM files found in: {series_dir.name}")
        return True
    
    logger.info(f"\nReorganizing: {series_dir.name}")
    logger.info(f"  Found {len(dicom_files)} DICOM files to move")
    
    if dry_run:
        logger.info(f"  [DRY RUN] Would create: {series_dir.name}/dicom/")
        logger.info(f"  [DRY RUN] Would move {len(dicom_files)} files")
        return True
    
    # Create dicom subdirectory
    dicom_dir.mkdir(exist_ok=True)
    logger.info(f"  Created: {series_dir.name}/dicom/")
    
    # Move files
    moved_count = 0
    failed_count = 0
    
    for dicom_file in dicom_files:
        try:
            dest = dicom_dir / dicom_file.name
            shutil.move(str(dicom_file), str(dest))
            moved_count += 1
        except Exception as e:
            logger.error(f"  Failed to move {dicom_file.name}: {e}")
            failed_count += 1
    
    logger.info(f"  Moved {moved_count} files successfully")
    if failed_count > 0:
        logger.warning(f"  Failed to move {failed_count} files")
    
    return failed_count == 0


def main(
    organized_dir: Path,
    dry_run: bool = False,
    skip_errors: bool = True,
) -> None:
    """Reorganize DICOM series directories by moving files into dicom subdirectories.
    
    This script processes an organized directory structure and moves all DICOM files
    from the root of each series folder into a 'dicom' subdirectory, creating a
    cleaner organization:
    
    Before: series_folder/[dicom_files]
    After:  series_folder/dicom/[dicom_files]
    
    :param organized_dir: Path to organized directory containing series folders
    :param dry_run: If True, only show what would be done without making changes
    :param skip_errors: If True, continue processing even if some series fail
    """
    logger.info("="*80)
    logger.info("DICOM Series Reorganization")
    logger.info("="*80)
    
    if not organized_dir.exists():
        logger.error(f"Directory does not exist: {organized_dir}")
        return
    
    if not organized_dir.is_dir():
        logger.error(f"Not a directory: {organized_dir}")
        return
    
    logger.info(f"\nOrganized directory: {organized_dir}")
    if dry_run:
        logger.info("DRY RUN MODE - No changes will be made")
    
    # Find all series directories (skip INDEX.md and other files)
    series_dirs = [d for d in organized_dir.iterdir() if d.is_dir()]
    
    if not series_dirs:
        logger.error("No series directories found")
        return
    
    logger.info(f"Found {len(series_dirs)} series directories\n")
    
    success_count = 0
    skip_count = 0
    fail_count = 0
    
    for series_dir in series_dirs:
        try:
            if reorganize_series_directory(series_dir, dry_run):
                success_count += 1
            else:
                fail_count += 1
                if not skip_errors:
                    logger.error("Stopping due to error (use --skip-errors to continue)")
                    break
        except Exception as e:
            logger.error(f"Error processing {series_dir.name}: {e}")
            fail_count += 1
            if not skip_errors:
                logger.error("Stopping due to error (use --skip-errors to continue)")
                break
    
    logger.info("\n" + "="*80)
    logger.info("Summary")
    logger.info("="*80)
    logger.info(f"Total series: {len(series_dirs)}")
    logger.info(f"Successfully processed: {success_count}")
    logger.info(f"Failed: {fail_count}")
    
    if dry_run:
        logger.info("\nThis was a DRY RUN - no changes were made")
        logger.info("Run without --dry-run to apply changes")
    else:
        logger.info("\nReorganization complete!")


def cli() -> None:
    """CLI entry point."""
    tyro.cli(main)


if __name__ == "__main__":
    cli()

