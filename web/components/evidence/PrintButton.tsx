"use client";

import styles from "./Evidence.module.css";

export function PrintButton() {
  return (
    <button type="button" className={styles.printButton} onClick={() => window.print()}>
      Print or save as PDF
    </button>
  );
}
