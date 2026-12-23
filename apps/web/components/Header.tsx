"use client";

import React from "react";
import Link from "next/link";

export default function Header() {
  return (
    <header className="sticky top-0 z-50 border-b border-gray-200 bg-white shadow-sm">
      <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2">
            <div className="rounded-lg bg-primary-600 px-3 py-2 text-white font-bold">
              🏠 PuneRealty
            </div>
          </Link>

          <nav className="hidden gap-8 md:flex">
            <Link href="/" className="text-gray-700 hover:text-primary-600 transition">
              Home
            </Link>
            <Link href="/projects" className="text-gray-700 hover:text-primary-600 transition">
              Projects
            </Link>
            <Link href="/map" className="text-gray-700 hover:text-primary-600 transition">
              Map
            </Link>
          </nav>

          <div className="flex gap-4">
            <button className="hidden rounded-lg border border-gray-300 px-4 py-2 text-gray-700 hover:bg-gray-50 md:block">
              Sign In
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
