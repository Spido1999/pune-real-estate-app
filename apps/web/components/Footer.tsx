"use client";

import React from "react";
import Link from "next/link";

export default function Footer() {
  return (
    <footer className="border-t border-gray-200 bg-gray-50 mt-16">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-4">
          <div>
            <h3 className="text-sm font-semibold text-gray-900">About</h3>
            <p className="mt-4 text-sm text-gray-600">
              PuneRealty is your platform to discover real estate projects in Pune. All data sourced from official
              MahaRERA registry.
            </p>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-gray-900">Quick Links</h3>
            <ul className="mt-4 space-y-2 text-sm text-gray-600">
              <li>
                <Link href="/" className="hover:text-primary-600">
                  Home
                </Link>
              </li>
              <li>
                <Link href="/projects" className="hover:text-primary-600">
                  Projects
                </Link>
              </li>
              <li>
                <Link href="/map" className="hover:text-primary-600">
                  Map
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-gray-900">Legal</h3>
            <ul className="mt-4 space-y-2 text-sm text-gray-600">
              <li>
                <a href="#" className="hover:text-primary-600">
                  Privacy Policy
                </a>
              </li>
              <li>
                <a href="#" className="hover:text-primary-600">
                  Terms of Service
                </a>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-gray-900">Data Source</h3>
            <p className="mt-4 text-sm text-gray-600">
              Data sourced from{" "}
              <a href="https://reale.in" target="_blank" rel="noopener" className="font-semibold hover:text-primary-600">
                reale.in
              </a>
              {" "}(CC BY 4.0)
            </p>
          </div>
        </div>

        <div className="mt-8 border-t border-gray-200 pt-8 text-center text-sm text-gray-600">
          <p>&copy; 2026 PuneRealty. All rights reserved. | Data: reale.in</p>
        </div>
      </div>
    </footer>
  );
}
