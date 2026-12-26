import React, { useLayoutEffect, useRef } from 'react';

interface DialogProps extends React.DialogHTMLAttributes<HTMLDialogElement> {
  label: string;
  onClose: () => void;
}

/** Native modal dialog: the browser traps focus, handles Esc and gives focus back on close. */
export const Dialog: React.FC<DialogProps> = ({ label, onClose, children, ...props }) => {
  const ref = useRef<HTMLDialogElement>(null);

  // A layout effect, because focus only returns if the dialog closes before React removes it
  useLayoutEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previousOverflow;
      dialog?.close();
    };
  }, []);

  return (
    <dialog
      {...props}
      ref={ref}
      aria-label={label}
      onCancel={(e) => {
        // A cancelled file picker also fires "cancel", which must not close the dialog
        if (e.target !== e.currentTarget) return;
        e.preventDefault();
        onClose();
      }}
    >
      {children}
    </dialog>
  );
};
