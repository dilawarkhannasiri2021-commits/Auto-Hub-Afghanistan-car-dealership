/* AutoHub — form-autostyle.js
   Applies design-system CSS classes to all Django-rendered form widgets
   that don't already have them. Runs once on DOMContentLoaded.
   This removes the need to add class= on every individual widget. */

document.addEventListener('DOMContentLoaded', function () {
  const content = document.querySelector('.page-content, .auth-card');
  if (!content) return;

  // Inputs → form-control
  content.querySelectorAll(
    'input:not([type="submit"]):not([type="button"]):not([type="checkbox"]):not([type="radio"]):not([type="file"]):not(.form-control):not(.lang-select)'
  ).forEach(el => el.classList.add('form-control'));

  // Selects → form-select
  content.querySelectorAll('select:not(.form-select):not(.lang-select)').forEach(el => el.classList.add('form-select'));

  // Textareas → form-control
  content.querySelectorAll('textarea:not(.form-control)').forEach(el => el.classList.add('form-control'));

  // File inputs → keep as-is but add class
  content.querySelectorAll('input[type="file"]:not(.form-control)').forEach(el => el.classList.add('form-control'));

  // Checkboxes inside .form-check get no extra class (correct already)
  // Standalone checkboxes outside form-check → just leave them
});
