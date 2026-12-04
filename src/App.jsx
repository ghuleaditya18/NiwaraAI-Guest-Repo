import { useState } from 'react'
import heroImg from './assets/hero.png'
import reactLogo from './assets/react.svg'
import viteLogo from './assets/vite.svg'
import './App.css'

function App() {
    return (
        <div className="page-shell" id="top">

            {/* Header */}

            <header className="site-header page-container">

                <div className="brand">
                    <span className="brand-mark">N</span>
                    <span className="brand-name">Niwara</span>
                </div>

                <p className="hotel-name">
                    The Regal Crown
                </p>

                <nav className="site-nav" aria-label="Guest modules">
                    <button type="button">FAQ</button>
                    <button type="button">Concierge</button>
                    <button type="button">Voice Call</button>
                </nav>

            </header>


            {/* Main Content */}

            <main className="main-content page-container">

                {/* Welcome Section */}

                <section
                    className="welcome-section"
                    aria-labelledby="welcome-title"
                >
                    <p className="welcome-label">
                        YOUR STAY, MADE SIMPLE
                    </p>

                    <h1 id="welcome-title">
                        Welcome to Your Stay
                    </h1>

                    <p>
                        Everything you need for a comfortable
                        and memorable stay, all in one place.
                    </p>
                </section>


                {/* Quick Information */}

                <section
                    className="quick-info-section"
                    aria-labelledby="quick-info-title"
                >

                    <div className="section-heading">
                        <h2 id="quick-info-title">
                            Quick Information
                        </h2>

                        <p>
                            Important details for your stay.
                        </p>
                    </div>


                    <div className="info-grid">

                        <article className="info-card">
                            <h3>Wi-Fi Information</h3>

                            <p>
                                Network details are available
                                at the front desk.
                            </p>
                        </article>


                        <article className="info-card">
                            <h3>Check-out</h3>

                            <p>
                                Please confirm your check-out
                                timing with the hotel reception.
                            </p>
                        </article>


                        <article className="info-card">
                            <h3>Breakfast</h3>

                            <p>
                                Contact the front desk for
                                today's breakfast timings.
                            </p>
                        </article>

                    </div>

                </section>


                {/* Ask Niwara Section */}

                <section
                    className="ask-section"
                    aria-labelledby="ask-title"
                    id="ask-niwara"
                >

                    <div className="section-heading">

                        <h2 id="ask-title">
                            Ask Niwara
                        </h2>

                        <p>
                            Have a question about your stay?
                            We're here to help.
                        </p>

                    </div>


                    <div className="ask-form">

                        <label
                            htmlFor="guest-question"
                        >
                            Your question
                        </label>

                        <input
                            type="text"
                            id="guest-question"
                            placeholder="Ask anything about your stay..."
                        />

                        <button type="button">
                            Send
                        </button>

                    </div>

                </section>

            </main>


            {/* Footer */}

            <footer
                className="site-footer page-container"
                id="front-desk"
            >

                <p>
                    Need assistance during your stay?
                </p>

                <a href="#front-desk">
                    Talk to Front Desk
                </a>

            </footer>

        </div>
    );
}

export default App
