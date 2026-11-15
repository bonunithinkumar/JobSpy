import os
import re
import shutil
import subprocess
import logging
from typing import Dict, Tuple, Optional

logger = logging.getLogger(__name__)

def find_latex_compiler() -> Tuple[Optional[str], Optional[str]]:
    """
    Finds an available LaTeX compiler on the system.
    Returns (executable_path, compiler_type) where compiler_type is 'tectonic', 'pdflatex', or 'xelatex'.
    """
    # 1. Check local virtual environment first
    venv_tectonic = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.venv/bin/tectonic"))
    if os.path.exists(venv_tectonic) and os.access(venv_tectonic, os.X_OK):
        return venv_tectonic, "tectonic"

    # 2. Check system paths for tectonic
    tectonic_bin = shutil.which("tectonic") or next(
        (p for p in ["/opt/homebrew/bin/tectonic", "/usr/local/bin/tectonic"] if os.path.exists(p)),
        None
    )
    if tectonic_bin:
        return tectonic_bin, "tectonic"

    # 3. Check for pdflatex
    pdflatex_bin = shutil.which("pdflatex") or next(
        (p for p in ["/Library/TeX/texbin/pdflatex", "/usr/local/bin/pdflatex", "/opt/homebrew/bin/pdflatex"] if os.path.exists(p)),
        None
    )
    if pdflatex_bin:
        return pdflatex_bin, "pdflatex"

    # 4. Check for xelatex
    xelatex_bin = shutil.which("xelatex") or next(
        (p for p in ["/Library/TeX/texbin/xelatex", "/usr/local/bin/xelatex", "/opt/homebrew/bin/xelatex"] if os.path.exists(p)),
        None
    )
    if xelatex_bin:
        return xelatex_bin, "xelatex"

    return None, None

def escape_latex(text: str) -> str:
    """
    Escapes LaTeX special characters in user text strings.
    Kept as a utility for text escaping without altering LaTeX markup tags.
    """
    if not text:
        return ""
    
    conv = {
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
        '\\': r'\textbackslash{}',
        '<': r'\textless{}',
        '>': r'\textgreater{}',
    }
    regex = re.compile('|'.join(re.escape(str(key)) for key in sorted(conv.keys(), key=lambda item: -len(item))))
    return regex.sub(lambda match: conv[match.group()], text)

def compile_latex_to_pdf(
    latex_source: str,
    job_id: int
) -> Tuple[bool, str, Optional[str], Optional[str]]:
    """
    Takes complete LaTeX source code and compiles it into a PDF for the given job_id.
    
    Returns:
        (success: bool, tex_path: str, pdf_path: Optional[str], error_message: Optional[str])
    """
    output_dir = f"data/resumes/{job_id}"
    os.makedirs(output_dir, exist_ok=True)
    
    tex_path = os.path.join(output_dir, "resume.tex")
    pdf_path = os.path.join(output_dir, "resume.pdf")
    
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(latex_source)
        
    compiler_path, compiler_type = find_latex_compiler()
    if not compiler_path:
        msg = "No LaTeX compiler found (tectonic, pdflatex, or xelatex). Please install tectonic via Homebrew or download binary."
        logger.warning(msg)
        return False, tex_path, None, msg

    try:
        if compiler_type == "tectonic":
            cmd = [compiler_path, "-X", "compile", "resume.tex"]
        else:
            cmd = [compiler_path, "-interaction=nonstopmode", "-halt-on-error", "resume.tex"]

        result = subprocess.run(
            cmd,
            cwd=output_dir,
            capture_output=True,
            text=True,
            timeout=45
        )

        if result.returncode == 0 and os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
            logger.info(f"Successfully compiled PDF for job {job_id} using {compiler_type}")
            # Clean up temporary aux/log files if generated
            for ext in [".aux", ".log", ".out", ".toc", ".fls", ".fdb_latexmk"]:
                temp_file = os.path.join(output_dir, f"resume{ext}")
                if os.path.exists(temp_file):
                    try:
                        os.remove(temp_file)
                    except Exception:
                        pass
            return True, tex_path, pdf_path, None
        else:
            error_output = result.stderr or result.stdout or "Compilation failed with no compiler output."
            # Extract relevant lines
            error_lines = [line for line in error_output.split("\n") if line.strip().startswith("!") or "error:" in line.lower() or "fatal" in line.lower()]
            clean_error = "\n".join(error_lines) if error_lines else error_output[:1000]
            logger.warning(f"LaTeX compilation failed for job {job_id}: {clean_error}")
            return False, tex_path, None, clean_error

    except subprocess.TimeoutExpired:
        msg = "LaTeX compilation timed out after 45 seconds."
        logger.error(msg)
        return False, tex_path, None, msg
    except Exception as e:
        msg = f"Unexpected error during LaTeX compilation: {e}"
        logger.error(msg)
        return False, tex_path, None, msg

def generate_resume_files(job_id: int, template_path: str, content: Dict[str, str]) -> Tuple[str, Optional[str]]:
    """
    Backwards-compatible helper for existing tests.
    Renders placeholders if provided and compiles with compile_latex_to_pdf.
    """
    try:
        with open(template_path, 'r', encoding='utf-8') as f:
            template = f.read()

        for key, value in content.items():
            placeholder = f"{{{{{key}}}}}"
            # Only escape if text is not already LaTeX
            template = template.replace(placeholder, value)

        success, tex_path, pdf_path, _ = compile_latex_to_pdf(template, job_id)
        return tex_path, pdf_path
    except Exception as e:
        logger.error(f"Failed to generate LaTeX in legacy helper for job {job_id}: {e}")
        raise
