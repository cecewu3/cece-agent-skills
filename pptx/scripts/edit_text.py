"""Replace one exact text run in a named slide shape and save a new PPTX."""

import argparse
from copy import copy
from pathlib import Path
import shutil
from zipfile import BadZipFile, ZipFile


def replace_text(source, output, slide_number, shape_name, old, new):
    from pptx import Presentation

    if source.suffix.lower() != ".pptx" or output.suffix.lower() != ".pptx":
        raise ValueError("Input and output must both be .pptx files.")
    with source.open("rb") as original, ZipFile(original) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("The presentation contains duplicate package members.")
        if any(name.lower().startswith("_xmlsignatures/") for name in names):
            raise ValueError("This presentation is signed. Use the owner's signing workflow.")
        deck = Presentation(original)
        if not 1 <= slide_number <= len(deck.slides):
            raise ValueError(f"Slide number must be between 1 and {len(deck.slides)}.")
        slide = deck.slides[slide_number - 1]
        shapes = [shape for shape in slide.shapes if shape.name == shape_name]
        if len(shapes) != 1 or not shapes[0].has_text_frame:
            raise ValueError("Expected one top-level text shape with the given name.")
        runs = [run for paragraph in shapes[0].text_frame.paragraphs
                for run in paragraph.runs if run.text == old]
        if len(runs) != 1:
            raise ValueError("Expected exactly one complete text run matching --old.")
        runs[0].text = new
        slide_path = slide.part.partname.lstrip("/")
        updated_slide = slide.part.blob

        # Repackage only the edited slide. Preserve untouched parts such as notes,
        # charts, animations on other slides, custom layouts and embedded objects.
        with output.open("xb") as stream:
            try:
                with ZipFile(stream, "w") as result:
                    result.comment = archive.comment
                    for item in archive.infolist():
                        if item.filename == slide_path:
                            result.writestr(copy(item), updated_slide)
                        else:
                            with archive.open(item) as src, result.open(copy(item), "w") as dst:
                                shutil.copyfileobj(src, dst)
            except BaseException:
                stream.close()
                output.unlink()
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="new file, in an existing directory")
    parser.add_argument("--slide", type=int, required=True, help="1-based slide number")
    parser.add_argument("--shape", required=True, help="exact shape name in the selection pane")
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    args = parser.parse_args()
    try:
        replace_text(args.source, args.output, args.slide, args.shape, args.old, args.new)
    except ModuleNotFoundError as exc:
        parser.exit(2, f"Missing Python module {exc.name}. This helper needs python-pptx.\n")
    except (BadZipFile, KeyError, OSError, ValueError) as exc:
        parser.exit(2, f"Could not edit the presentation: {exc}\n")


if __name__ == "__main__":
    main()
