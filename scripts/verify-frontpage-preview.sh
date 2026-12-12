#!/bin/bash
# Verify the preview (Employee + Admin) matches the new shared front-page
# design: header band with blue company + Title Case title between the
# logos, NO metadata line, Report No./Date first in the table, sign-off
# present, logo boxes 100pt x 75pt (133px x 100px).
set -u
cd /home/z/my-project
S() { agent-browser "$@"; }

run_checks() {  # $1 = role label
  sleep 2
  echo "── $1 DOM checks ──"
  S eval "(() => {
    const card = Array.from(document.querySelectorAll('div')).find(d => d.className && String(d.className).includes('min-h-[210mm]') === false && d.querySelector && d.textContent.includes('ARUN TECH INDUSTRIAL SERVICES PVT LTD'));
    const root = document.querySelector('main, body');
    const text = root.innerText;
    const company = Array.from(root.querySelectorAll('div')).find(d => d.textContent.trim() === 'ARUN TECH INDUSTRIAL SERVICES PVT LTD');
    const title = Array.from(root.querySelectorAll('div')).find(d => /Report$/.test(d.textContent.trim()) && d.children.length === 0);
    const boxes = Array.from(root.querySelectorAll('div')).filter(d => d.style && d.style.height === '75pt');
    const signOff = text.includes('Sign-Off') && text.includes('Inspected By') && text.includes('Second Reviewed By') && text.includes('Approved By');
    return JSON.stringify({
      metadataLine: /Report No:.*Rev:.*Status:/.test(text),
      companyColour: company ? getComputedStyle(company).color : 'nf',
      companyFont: company ? getComputedStyle(company).fontSize : 'nf',
      titleText: title ? title.textContent.trim() : 'nf',
      titleFont: title ? getComputedStyle(title).fontSize : 'nf',
      logoBoxCount: boxes.length,
      logoBoxSize: boxes[0] ? boxes[0].getBoundingClientRect().width.toFixed(0) + 'x' + boxes[0].getBoundingClientRect().height.toFixed(0) : 'nf',
      tableFirstLabels: (() => {
        const labs = Array.from(root.querySelectorAll('div')).filter(d => d.className && String(d.className).includes('bg-zinc-100')).slice(0,4).map(d => d.textContent.trim());
        return labs;
      })(),
      signOffPresent: signOff
    });
  })()"
  echo ""
}

# ── EMPLOYEE ──
S open http://localhost:3000 >/dev/null
S find label "Email" fill "inspector@inspections.demo" >/dev/null
S find label "Password" fill "inspector123" >/dev/null
S find role button click --name "Sign in" >/dev/null
S wait --load networkidle >/dev/null; sleep 2
S find text "Report History" click >/dev/null
S wait --load networkidle >/dev/null; sleep 1
S eval "(() => { const row = Array.from(document.querySelectorAll('tbody tr')).find(t => t.textContent.includes('TK-RT-001')); if (!row) return 'row-not-found'; row.dispatchEvent(new MouseEvent('click', { bubbles: true })); return 'nav'; })()"
S wait --load networkidle >/dev/null; sleep 2
run_checks "EMPLOYEE (TK-RT-001 preview)"
S screenshot /tmp/render/preview-employee.png >/dev/null && echo "employee screenshot saved"

# sign out
S eval "(() => { const b = Array.from(document.querySelectorAll('button')).find(b => b.textContent.toLowerCase().includes('sign out')); if (b) { b.click(); return 'ok'; } return 'nf'; })()" >/dev/null
sleep 2

# ── ADMIN ──
S find label "Email" fill "admin@inspections.demo" >/dev/null
S find label "Password" fill "admin123" >/dev/null
S find role button click --name "Sign in" >/dev/null
S wait --load networkidle >/dev/null; sleep 2
S find text "Report History" click >/dev/null
S wait --load networkidle >/dev/null; sleep 1
S eval "(() => { const row = Array.from(document.querySelectorAll('tbody tr')).find(t => t.textContent.includes('TK-RT-001')); if (!row) return 'row-not-found'; row.dispatchEvent(new MouseEvent('click', { bubbles: true })); return 'nav'; })()"
S wait --load networkidle >/dev/null; sleep 2
run_checks "ADMIN (TK-RT-001 review screen)"
S screenshot /tmp/render/preview-admin.png >/dev/null && echo "admin screenshot saved"
S close >/dev/null
echo "── done ──"
