import 'package:flutter/material.dart';

void main() {
  runApp(const LiveCheckApp());
}

/// Three screens: a list, a form, and a result with a value that can be wrong.
class LiveCheckApp extends StatelessWidget {
  const LiveCheckApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Live check',
      home: const HomeScreen(),
    );
  }
}

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Home')),
      body: ListView(
        children: <Widget>[
          const ListTile(title: Text('First row'), key: Key('row_1')),
          const ListTile(title: Text('Second row'), key: Key('row_2')),
          const ListTile(title: Text('Third row'), key: Key('row_3')),
          Padding(
            padding: const EdgeInsets.all(16),
            child: ElevatedButton(
              key: const Key('open_form'),
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => const FormScreen()),
              ),
              child: const Text('Open form'),
            ),
          ),
        ],
      ),
    );
  }
}

class FormScreen extends StatefulWidget {
  const FormScreen({super.key});

  @override
  State<FormScreen> createState() => _FormScreenState();
}

class _FormScreenState extends State<FormScreen> {
  final TextEditingController _controller = TextEditingController();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Sign in')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: <Widget>[
            TextField(
              key: const Key('email_field'),
              controller: _controller,
              decoration: const InputDecoration(labelText: 'Email'),
            ),
            const SizedBox(height: 16),
            ElevatedButton(
              key: const Key('submit'),
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute<void>(builder: (_) => const DoneScreen()),
              ),
              child: const Text('Submit'),
            ),
          ],
        ),
      ),
    );
  }
}

class DoneScreen extends StatelessWidget {
  const DoneScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Done')),
      body: const Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Text('Welcome, Ahmed', key: Key('welcome')),
            SizedBox(height: 8),
            Text('Balance: 500', key: Key('balance')),
          ],
        ),
      ),
    );
  }
}
