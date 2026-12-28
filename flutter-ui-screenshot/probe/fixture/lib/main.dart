// The known screen. Every number below is the truth the skill is measured
// against: 390x844 at 3x, 16px page padding, 12px gaps, 20/16/13 type,
// a #1E2026 card with a 12px radius and a 1px #2A2D34 border.
import 'package:flutter/material.dart';

const Color kBackground = Color(0xFF0E0F12);
const Color kCard = Color(0xFF1E2026);
const Color kBorder = Color(0xFF2A2D34);
const Color kText = Color(0xFFEDEDED);
const Color kMuted = Color(0xFF8A8F98);
const Color kAccent = Color(0xFF14B8A6);

class FixtureApp extends StatelessWidget {
  const FixtureApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: false,
        scaffoldBackgroundColor: kBackground,
        fontFamily: 'Roboto',
      ),
      home: const FixtureScreen(),
    );
  }
}

class FixtureScreen extends StatelessWidget {
  const FixtureScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Order summary',
                  style: TextStyle(fontSize: 20, height: 1.4, fontWeight: FontWeight.w700, color: kText)),
              const SizedBox(height: 12),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: kCard,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: kBorder, width: 1),
                ),
                child: const Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text('Total', style: TextStyle(fontSize: 16, height: 1.5, fontWeight: FontWeight.w600, color: kText)),
                    Text('EGP 240', style: TextStyle(fontSize: 16, height: 1.5, fontWeight: FontWeight.w600, color: kText)),
                  ],
                ),
              ),
              const SizedBox(height: 12),
              const Text('Shipping is calculated at checkout.',
                  style: TextStyle(fontSize: 13, height: 1.4, color: kMuted)),
              const SizedBox(height: 12),
              const Divider(height: 1, thickness: 1, color: kBorder),
              const SizedBox(height: 12),
              SizedBox(
                width: double.infinity,
                height: 48,
                child: DecoratedBox(
                  decoration: BoxDecoration(color: kAccent, borderRadius: BorderRadius.circular(24)),
                  child: const Center(
                    child: Text('Pay now',
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: Color(0xFF0B0F0E))),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
