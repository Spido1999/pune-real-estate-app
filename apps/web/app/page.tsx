"use client";

import React from "react";
import Link from "next/link";

export default function HomePage() {
  return (
    <div className="space-y-16">
      {/* Hero Section */}
      <section className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-primary-600 to-primary-900 px-6 py-24 text-white">
        <div className="mx-auto max-w-2xl">
          <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
            Discover Your Dream Flat in Pune
          </h1>
          <p className="mt-4 text-lg text-primary-100">
            Browse all official MahaRERA registered projects. Filter by area, budget, status, and possession date.
          </p>

          <div className="mt-8 flex flex-col gap-4 sm:flex-row">
            <Link
              href="/projects"
              className="rounded-lg bg-white px-6 py-3 font-semibold text-primary-600 hover:bg-gray-100 transition text-center"
            >
              Browse Projects
            </Link>
            <Link
              href="/map"
              className="rounded-lg border-2 border-white px-6 py-3 font-semibold text-white hover:bg-primary-700 transition text-center"
            >
              View on Map
            </Link>
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section className="grid grid-cols-1 gap-8 md:grid-cols-4">
        <div className="rounded-lg border border-gray-200 bg-white p-6 text-center">
          <div className="text-3xl font-bold text-primary-600">13,282+</div>
          <p className="mt-2 text-gray-600">Projects Listed</p>
        </div>
        <div className="rounded-lg border border-gray-200 bg-white p-6 text-center">
          <div className="text-3xl font-bold text-primary-600">50+</div>
          <p className="mt-2 text-gray-600">Areas Covered</p>
        </div>
        <div className="rounded-lg border border-gray-200 bg-white p-6 text-center">
          <div className="text-3xl font-bold text-primary-600">100%</div>
          <p className="mt-2 text-gray-600">RERA Registered</p>
        </div>
        <div className="rounded-lg border border-gray-200 bg-white p-6 text-center">
          <div className="text-3xl font-bold text-primary-600">Live</div>
          <p className="mt-2 text-gray-600">Updated Weekly</p>
        </div>
      </section>

      {/* Features Section */}
      <section>
        <h2 className="text-3xl font-bold text-gray-900 mb-12">Features</h2>
        <div className="grid grid-cols-1 gap-8 md:grid-cols-3">
          <div className="rounded-lg border border-gray-200 bg-white p-6">
            <div className="text-3xl mb-3">🔍</div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">Advanced Filters</h3>
            <p className="text-gray-600">
              Filter by locality, project status, price range, BHK configuration, and possession date.
            </p>
          </div>

          <div className="rounded-lg border border-gray-200 bg-white p-6">
            <div className="text-3xl mb-3">🗺️</div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">Interactive Map</h3>
            <p className="text-gray-600">
              Visualize projects on an interactive map. Find nearby projects with just a click.
            </p>
          </div>

          <div className="rounded-lg border border-gray-200 bg-white p-6">
            <div className="text-3xl mb-3">📄</div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">Official Documents</h3>
            <p className="text-gray-600">
              Access MahaRERA registration details, layout plans, and legal documents.
            </p>
          </div>

          <div className="rounded-lg border border-gray-200 bg-white p-6">
            <div className="text-3xl mb-3">⏱️</div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">Possession Timeline</h3>
            <p className="text-gray-600">
              Track possession dates, delays, and project status updates in real-time.
            </p>
          </div>

          <div className="rounded-lg border border-gray-200 bg-white p-6">
            <div className="text-3xl mb-3">🏢</div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">Project Details</h3>
            <p className="text-gray-600">
              Get comprehensive project information, unit configurations, and pricing.
            </p>
          </div>

          <div className="rounded-lg border border-gray-200 bg-white p-6">
            <div className="text-3xl mb-3">📱</div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">Mobile Friendly</h3>
            <p className="text-gray-600">
              Browse projects on the go. Fully responsive design for all devices.
            </p>
          </div>
        </div>
      </section>

      {/* Categories Section */}
      <section>
        <h2 className="text-3xl font-bold text-gray-900 mb-12">Project Categories</h2>
        <div className="grid grid-cols-1 gap-6 md:grid-cols-4">
          <Link
            href="/projects?category=new_launch"
            className="group rounded-lg border border-gray-200 bg-white p-6 hover:shadow-lg transition"
          >
            <div className="text-3xl mb-3 group-hover:scale-110 transition">🆕</div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">New Launch</h3>
            <p className="text-sm text-gray-600">Recently launched projects in the last 30 days.</p>
          </Link>

          <Link
            href="/projects?category=coming_launch"
            className="group rounded-lg border border-gray-200 bg-white p-6 hover:shadow-lg transition"
          >
            <div className="text-3xl mb-3 group-hover:scale-110 transition">⏳</div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Coming Soon</h3>
            <p className="text-sm text-gray-600">Projects launching within the next 90 days.</p>
          </Link>

          <Link
            href="/projects?category=under_construction"
            className="group rounded-lg border border-gray-200 bg-white p-6 hover:shadow-lg transition"
          >
            <div className="text-3xl mb-3 group-hover:scale-110 transition">🏗️</div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Under Construction</h3>
            <p className="text-sm text-gray-600">Projects currently under active construction.</p>
          </Link>

          <Link
            href="/projects?category=ready_possession"
            className="group rounded-lg border border-gray-200 bg-white p-6 hover:shadow-lg transition"
          >
            <div className="text-3xl mb-3 group-hover:scale-110 transition">✅</div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Ready Possession</h3>
            <p className="text-sm text-gray-600">Move-in ready projects available now.</p>
          </Link>
        </div>
      </section>

      {/* CTA Section */}
      <section className="rounded-2xl bg-gradient-to-r from-primary-50 to-primary-100 p-12 text-center">
        <h2 className="text-3xl font-bold text-gray-900 mb-4">Ready to Find Your Home?</h2>
        <p className="text-lg text-gray-700 mb-8 max-w-2xl mx-auto">
          Explore thousands of RERA-registered projects across Pune. Compare, filter, and discover the perfect property for your needs.
        </p>
        <Link
          href="/projects"
          className="inline-block rounded-lg bg-primary-600 px-8 py-4 font-semibold text-white hover:bg-primary-700 transition"
        >
          Start Browsing Now
        </Link>
      </section>
    </div>
  );
}
