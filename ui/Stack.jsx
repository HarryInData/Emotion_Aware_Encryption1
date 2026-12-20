import React from "react";
import { motion, useReducedMotion } from "framer-motion";

// Isometric glass plates. The same paths define the top and the illuminated rim.
export default function Stack() {
  const still = useReducedMotion();
  const top =
    "M119 109 Q110 104 119 99 L237 41 Q248 36 259 41 L377 99 Q386 104 377 109 L259 168 Q248 173 237 168Z";
  return (
    <svg className="stack" viewBox="0 0 480 300" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id="rim">
          <stop stopColor="#083fbb" />
          <stop offset=".035" stopColor="#289aff" />
          <stop offset=".11" stopColor="#0c50c3" />
          <stop offset=".455" stopColor="#1c66ef" />
          <stop offset=".50" stopColor="#66defd" />
          <stop offset=".54" stopColor="#0753d6" />
          <stop offset=".88" stopColor="#0b2a82" />
          <stop offset="1" stopColor="#498aff" />
        </linearGradient>
        <linearGradient id="glass" x2=".9" y2=".4">
          <stop stopColor="#70ecff" />
          <stop offset=".37" stopColor="#3481fe" />
          <stop offset="1" stopColor="#193bb4" />
        </linearGradient>
        <linearGradient id="light" x2=".85" y2=".3">
          <stop stopColor="#48bfff" />
          <stop offset=".55" stopColor="#e0fcff" />
          <stop offset="1" stopColor="#598bfa" />
        </linearGradient>
        <filter id="glow" x="-60%" y="-80%" width="220%" height="280%">
          <feGaussianBlur stdDeviation="7" />
        </filter>
        <pattern
          id="matrix"
          width="18"
          height="9"
          patternUnits="userSpaceOnUse"
        >
          <circle cx="1" cy="1" r=".8" fill="white" opacity=".47" />
          <circle cx="10" cy="5.5" r=".8" fill="white" opacity=".47" />
        </pattern>
      </defs>
      {Array.from({ length: 17 }, (_, i) => (
        <path
          key={i}
          d={
            "M-100 " +
            (i * 28 - 220) +
            "l700 350 M600 " +
            (i * 28 - 220) +
            "l-700 350"
          }
          stroke="#619fff"
          opacity=".16"
        />
      ))}
      <g stroke="#56c8ff" strokeWidth="1.2" opacity=".72">
        <path d="M-20 254L150 169M12 78L107 125V155L150 177M370 156L530 76M360 188L550 283M256 68L412 -10M230 202L155 240H103L-15 299" />
      </g>
      {[
        [107, 125],
        [407, 207],
        [451, 116],
        [103, 240],
        [60, 214],
        [340, 26],
        [155, 240],
      ].map(([x, y]) => (
        <g key={x}>
          <circle cx={x} cy={y} r="8" fill="#30bfff" filter="url(#glow)" />
          <circle cx={x} cy={y} r="2.3" fill="#a7f5ff" />
        </g>
      ))}
      <path
        d={top}
        transform="translate(0,108)"
        stroke="#3888ff"
        strokeDasharray="3 4"
        opacity=".8"
      />
      <motion.g
        animate={still ? {} : { y: [0, -6, 0] }}
        transition={{ duration: 5, repeat: Infinity, ease: "easeInOut" }}
      >
        {[84, 42, 0].map((y) => (
          <g key={y} transform={"translate(0," + y + ")"}>
            <path
              d={top}
              stroke="#00afff"
              strokeWidth="9"
              transform="translate(0,14)"
              filter="url(#glow)"
            />
            <path
              d="M114.5 104v15q0 4 5 6l118 59q11 5 22 0l118-59q5-2 5-6v-15"
              fill="url(#rim)"
              stroke="#6cb8ff"
            />
            <path
              d={top}
              fill={y === 0 ? "url(#glass)" : "#0b3ea6"}
              stroke="url(#light)"
              strokeWidth="2"
            />
            <path d={top} fill="url(#matrix)" opacity=".55" />
            <path
              d={top}
              transform="translate(24.8,10.4) scale(.9)"
              stroke="#99ddff"
              opacity=".65"
            />
            {[0, 1, 2].map((i) => (
              <circle
                key={i}
                cx={349 + i * 7}
                cy={130 - i * 3.5}
                r="1.6"
                fill="#aefbff"
              />
            ))}
          </g>
        ))}
        <g
          transform="translate(248 98) scale(1 .64) rotate(-37)"
          strokeLinejoin="round"
        >
          <path
            d="M-23 1V-19a23 23 0 0146 0V1"
            stroke="#133caf"
            strokeWidth="12"
            transform="translate(-4,6)"
          />
          <path
            d="M-23 1V-19a23 23 0 0146 0V1"
            stroke="#ecfaff"
            strokeWidth="10"
          />
          <rect x="-43" y="-1" width="78" height="59" rx="11" fill="#114ca1" />
          <rect
            x="-39"
            y="-8"
            width="78"
            height="59"
            rx="11"
            fill="#eefaff"
            stroke="white"
            strokeWidth="2"
          />
          <circle cy="16" r="8" fill="#1256cf" />
          <path
            d="M0 17v14"
            stroke="#1256cf"
            strokeWidth="8"
            strokeLinecap="round"
          />
        </g>
      </motion.g>
    </svg>
  );
}
