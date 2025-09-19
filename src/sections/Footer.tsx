  "use client";

import React from "react";
import Link from "next/link";
import { ArrowRight, Instagram, Linkedin, X as XIcon } from "lucide-react";

const about = [
  { name: "About", href: "#" },
  { name: "Careers", href: "#" },
  { name: "Contact", href: "#" },
];

const product = [
  { name: "How it works", href: "#" },
  { name: "Security", href: "#" },
  { name: "Pricing", href: "#" },
];

export default function Footer() {
  return (
    <footer className="relative mx-auto max-w-7xl px-3 sm:px-6 lg:px-8 py-10">
      {/* rounded, premium card */}
      <div className="relative overflow-hidden rounded-3xl border border-[#e9e9e9] bg-[linear-gradient(180deg,#ebf9ff_0%,#f7fffe_100%)] shadow-[0_10px_35px_rgba(10,35,66,0.06)]">
        {/* animated decorative band under content */}
        <AnimatedBand />

        <div className="relative z-10 px-5 sm:px-10 py-12 sm:py-16">
          {/* top */}
          <div className="flex flex-col gap-8 md:flex-row md:items-start md:justify-between">
            {/* company */}
            <div className="max-w-xl">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-xl bg-[#1e3a8a]" />
                <h2 className="text-xl font-extrabold tracking-wide text-[#0a2342]">
                  BOOTCODING PVT LTD
                </h2>
              </div>

              <div className="mt-5 space-y-2 text-slate-700">
                <p className="max-w-sm">
                  110/2, First Floor, near Kamla Nehru College, Sakkardara,
                  Nagpur, Maharashtra 440024
                </p>
                <p>
                  <a
                    href="mailto:bootcoding@gmail.com"
                    className="underline decoration-sky-300 underline-offset-4 hover:text-sky-900"
                  >
                    bootcoding@gmail.com
                  </a>{" "}
                  <span className="text-slate-400">•</span>{" "}
                  <a
                    href="mailto:hr@bootcoding.in"
                    className="underline decoration-sky-300 underline-offset-4 hover:text-sky-900"
                  >
                    hr@bootcoding.in
                  </a>
                </p>
              </div>

              {/* socials */}
              <div className="mt-6 flex gap-3">
                <SocialSquare label="X" href="#">
                  <XIcon className="h-5 w-5" />
                </SocialSquare>
                <SocialSquare label="Instagram" href="#">
                  <Instagram className="h-5 w-5" />
                </SocialSquare>
                <SocialSquare label="LinkedIn" href="#">
                  <Linkedin className="h-5 w-5" />
                </SocialSquare>
              </div>
            </div>

            {/* links */}
            <div className="grid grid-cols-2 gap-10 sm:gap-14 md:grid-cols-3">
              <div>
                <h3 className="text-sm font-semibold tracking-wide text-[#0a2342]">
                  ABOUT US
                </h3>
                <ul className="mt-4 space-y-3">
                  {about.map((i) => (
                    <li key={i.name}>
                      <Link
                        href={i.href}
                        className="text-slate-700 hover:text-sky-900"
                      >
                        {i.name}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h3 className="text-sm font-semibold tracking-wide text-[#0a2342]">
                  PRODUCT
                </h3>
                <ul className="mt-4 space-y-3">
                  {product.map((i) => (
                    <li key={i.name}>
                      <Link
                        href={i.href}
                        className="text-slate-700 hover:text-sky-900"
                      >
                        {i.name}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>

              {/* subscribe */}
              <div className="col-span-2 md:col-span-1">
                <h3 className="text-sm font-semibold tracking-wide text-[#0a2342]">
                  JOIN OUR LIST
                </h3>
                <p className="mt-3 text-slate-700">
                  Monthly updates on features and case studies.
                </p>

                <form
                  className="mt-5 flex items-stretch rounded-2xl bg-white/80 ring-1 ring-[#e9e9e9] shadow-sm"
                  onSubmit={(e) => e.preventDefault()}
                >
                  <input
                    type="email"
                    required
                    placeholder="Enter your email..."
                    className="w-full rounded-l-2xl bg-transparent px-4 py-3 text-slate-800 placeholder:text-slate-400 focus:outline-none"
                  />
                  <button
                    aria-label="Subscribe"
                    className="m-1 inline-flex items-center justify-center rounded-xl bg-gradient-to-br from-sky-500 to-blue-600 px-3 py-2 text-white hover:from-sky-600 hover:to-blue-700"
                  >
                    <ArrowRight className="h-5 w-5" />
                  </button>
                </form>
              </div>
            </div>
          </div>

          {/* bottom */}
          <div className="relative z-10 border-t border-[#e9e9e9] px-5 sm:px-10 py-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-slate-600">
              © 2025 Bootcoding Pvt. Ltd. All rights reserved.
            </p>
            <nav className="flex flex-wrap gap-x-6 gap-y-2">
              <Link href="#" className="text-slate-700 hover:text-sky-900">
                Terms
              </Link>
              <Link href="#" className="text-slate-700 hover:text-sky-900">
                Privacy
              </Link>
              <Link href="#" className="text-slate-700 hover:text-sky-900">
                Security
              </Link>
            </nav>
          </div>
        </div>
      </div>
    </footer>
  );
}

/* socials */
function SocialSquare({
  children,
  label,
  href,
}: {
  children: React.ReactNode;
  label: string;
  href: string;
}) {
  return (
    <Link
      href={href}
      aria-label={label}
      className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-white/90 ring-1 ring-[#e9e9e9] shadow-sm hover:bg-white"
    >
      <span className="text-slate-700">{children}</span>
    </Link>
  );
}

/* decorative animated band */
function AnimatedBand() {
  return (
    <>
      {/* soft gradient glow */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-x-0 -top-40 h-64 blur-2xl"
        style={{
          background:
            "radial-gradient(60% 60% at 50% 50%, rgba(56,149,255,0.20) 0%, rgba(56,149,255,0.08) 40%, rgba(255,255,255,0) 70%)",
        }}
      />
      {/* marquee of hiring keywords */}
      <div className="pointer-events-none absolute inset-x-0 top-1/2 -translate-y-1/2 opacity-60">
        <div className="relative h-10 overflow-hidden">
          <div className="animate-marquee whitespace-nowrap text-sm font-medium">
            {Array.from({ length: 8 }).map((_, i) => (
              <span
                key={i}
                className="mx-6 inline-flex items-center rounded-full border border-[#e9e9e9] bg-white/70 px-4 py-1 text-slate-600 shadow-[0_2px_10px_rgba(2,132,199,0.06)]"
              >
                {i % 4 === 0 && "AI Interviews"}
                {i % 4 === 1 && "Ranked Shortlists"}
                {i % 4 === 2 && "Structured Feedback"}
                {i % 4 === 3 && "Faster Hiring"}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* bottom gradient edge */}
      <div className="pointer-events-none absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-[#ebf9ff] to-transparent" />

      <style jsx>{`
        .animate-marquee {
          display: inline-block;
          padding-left: 100%;
          animation: marquee 18s linear infinite;
          background: linear-gradient(
              90deg,
              rgba(30, 136, 229, 0.12),
              rgba(30, 136, 229, 0.04)
            ),
            transparent;
          mask-image: linear-gradient(90deg, transparent 0, #000 10%, #000 90%, transparent 100%);
        }
        @keyframes marquee {
          0% {
            transform: translateX(0);
          }
          100% {
            transform: translateX(-50%);
          }
        }
      `}</style>
    </>
  );
}
