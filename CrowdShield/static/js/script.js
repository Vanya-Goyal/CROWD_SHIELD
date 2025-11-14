document.addEventListener('DOMContentLoaded', function() {
    // Counter Animation
    function animateCounters() {
        const counters = document.querySelectorAll('.stat-number[data-count]');
        
        counters.forEach(counter => {
            const target = parseFloat(counter.getAttribute('data-count'));
            const duration = 2000;
            const step = target / (duration / 16);
            let current = 0;
            
            const updateCounter = () => {
                current += step;
                if (current < target) {
                    if (target % 1 === 0) {
                        counter.textContent = Math.floor(current);
                    } else {
                        counter.textContent = current.toFixed(1);
                    }
                    requestAnimationFrame(updateCounter);
                } else {
                    if (target % 1 === 0) {
                        counter.textContent = target.toLocaleString();
                    } else {
                        counter.textContent = target.toFixed(1);
                    }
                }
            };
            
            updateCounter();
        });
    }

    // Scroll Animations
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -100px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('revealed');
                
                // Animate counters when stats section is visible
                if (entry.target.classList.contains('stats-section') || 
                    entry.target.classList.contains('hero-stats')) {
                    setTimeout(animateCounters, 500);
                }
            }
        });
    }, observerOptions);

    // Observe all animated elements
    const animatedElements = document.querySelectorAll(
        '.section-title, .section-subtitle, .process-step, .stat-card, .newspaper'
    );
    
    animatedElements.forEach(element => {
        observer.observe(element);
    });

    // Newspaper 3D Animation on Scroll
    let lastScrollY = window.scrollY;
    const newspapers = document.querySelectorAll('.newspaper');
    
    function handleNewspaperScroll() {
        const scrollY = window.scrollY;
        const scrollDelta = scrollY - lastScrollY;
        
        newspapers.forEach((paper, index) => {
            const rect = paper.getBoundingClientRect();
            const isInView = rect.top < window.innerHeight * 0.8 && rect.bottom > 0;
            
            if (isInView) {
                const delay = index * 200;
                setTimeout(() => {
                    paper.classList.add('revealed');
                }, delay);
                
                // Add subtle parallax effect
                const speed = 0.3 + (index * 0.1);
                paper.style.transform = `translateY(${scrollY * speed}px) rotate(${scrollDelta * 0.1}deg)`;
            }
        });
        
        lastScrollY = scrollY;
    }

    // Enhanced newspaper headline animation
    function animateNewspaperHeadlines() {
        const headlines = document.querySelectorAll('.newspaper-headline');
        
        headlines.forEach((headline, index) => {
            const text = headline.getAttribute('data-text');
            headline.innerHTML = '';
            
            for (let i = 0; i < text.length; i++) {
                const span = document.createElement('span');
                span.textContent = text[i];
                span.style.opacity = '0';
                span.style.transform = 'translateY(20px) rotateY(90deg)';
                span.style.display = 'inline-block';
                span.style.transition = `all 0.6s ease ${i * 0.05}s`;
                headline.appendChild(span);
            }
            
            // Trigger animation when newspaper is revealed
            const newspaper = headline.closest('.newspaper');
            if (newspaper.classList.contains('revealed')) {
                setTimeout(() => {
                    const letters = headline.querySelectorAll('span');
                    letters.forEach((letter, letterIndex) => {
                        setTimeout(() => {
                            letter.style.opacity = '1';
                            letter.style.transform = 'translateY(0) rotateY(0)';
                        }, letterIndex * 50);
                    });
                }, 500);
            }
        });
    }

    // Initialize newspaper animations
    setTimeout(animateNewspaperHeadlines, 1000);

    // Smooth scrolling for navigation
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Form handling
    const signupForm = document.querySelector('.email-form');
    if (signupForm) {
        signupForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const emailInput = this.querySelector('.email-input');
            const submitBtn = this.querySelector('.signup-submit');
            
            if (emailInput.value) {
                submitBtn.textContent = 'Signing Up...';
                submitBtn.disabled = true;
                
                setTimeout(() => {
                    alert('Thank you! Your free trial has been activated.');
                    submitBtn.textContent = 'Sign up free';
                    submitBtn.disabled = false;
                    emailInput.value = '';
                }, 2000);
            }
        });
    }

    // Social button interactions
    document.querySelectorAll('.social-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const provider = this.textContent.trim();
            alert(`Redirecting to ${provider} authentication...`);
        });
    });

    // Scroll event listener for newspaper animations
    window.addEventListener('scroll', handleNewspaperScroll);
    
    // Initial check for elements in view
    setTimeout(() => {
        handleNewspaperScroll();
    }, 100);

    console.log('SafeCrowd AI - Premium Onyx Design Loaded!');
});

// Add CSS for letter animations
const style = document.createElement('style');
style.textContent = `
    .newspaper-headline span {
        transition: all 0.6s cubic-bezier(0.25, 0.46, 0.45, 0.94);
    }
    
    .newspaper.revealed .newspaper-headline span {
        opacity: 1 !important;
        transform: translateY(0) rotateY(0) !important;
    }
`;
document.head.appendChild(style);